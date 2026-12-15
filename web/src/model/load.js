// Loads the tree's files (the proposal log, research, questions, runs, and metric JSON) into the lookup
// tables the views use. Nothing here decides what's in the tree at a date: stateAt() in model.js replays
// the log for that. These tables only hold each record's content, keyed for lookup.
import DATA from 'virtual:tree-data';

export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

// Month 1 is the first month any metric has data for.
const FIRST = Object.values(DATA.metrics).flatMap((m) => Object.keys(m.values)).sort()[0];
const [Y0, M0] = FIRST.split('-').map(Number);
export function monthIndex(ym) { const [y, m] = String(ym).split('-').map(Number); return (y - Y0) * 12 + (m - M0) + 1; }
export function ymOf(m) { const i = M0 - 1 + (m - 1), y = Y0 + Math.floor(i / 12), mo = ((i % 12) + 12) % 12 + 1; return y + '-' + String(mo).padStart(2, '0'); }

const nodeKey = (n) => 'n' + n;
const ref = (x) => (typeof x === 'number' ? nodeKey(x) : x);
const driverEnds = (name) => name.split('→').map((x) => nodeKey(Number(x)));

export const RUNS = DATA.runs.map((r) => ({ id: r.run, landed: r.landed, date: r.date, through: monthIndex(r.through) }));
export const METRICS = DATA.metrics;
export const COMPANY = DATA.company;
// The desktop canvas, laid out when the page builds (web/layout.js): node positions, link routes, pill spots, and size.
export const LAYOUT = DATA.layout.LAYOUT, ROUTES = DATA.layout.ROUTES, CANVAS = { w: DATA.layout.width, h: DATA.layout.height };

// ---------- Formulas: a small expression language over node refs ({5}, {1}[-12] for a lag), metric names, numbers, + − × ÷, parentheses, and % ----------
function tokenize(src) {
  const out = [], s = src.trim(), re = /\s*(?:\{(\d+)\}(?:\[(-?\d+)\])?|([a-z_][a-z0-9_]*)|(\d+(?:\.\d+)?)|([-+*/()%]))/y;
  let pos = 0;
  while (pos < s.length) {
    re.lastIndex = pos;
    const m = re.exec(s);
    if (!m) throw new Error('Cannot read formula: ' + src);
    pos = re.lastIndex;
    if (m[1]) out.push({ t: 'node', n: nodeKey(Number(m[1])), lag: m[2] ? Number(m[2]) : 0 });
    else if (m[3]) out.push({ t: 'metric', name: m[3] });
    else if (m[4]) out.push({ t: 'num', v: Number(m[4]) });
    else out.push({ t: 'op', v: m[5] });
  }
  return out;
}
function parse(tokens) {
  let i = 0;
  const peek = () => tokens[i], op = (v) => peek() && peek().t === 'op' && peek().v === v;
  const expr = () => { let a = term(); while (op('+') || op('-')) { const o = tokens[i++].v; a = { t: 'bin', o, a, b: term() }; } return a; };
  const term = () => { let a = factor(); while (op('*') || op('/')) { const o = tokens[i++].v; a = { t: 'bin', o, a, b: factor() }; } return a; };
  const factor = () => { let a = primary(); if (op('%')) { i++; a = { t: 'pct', a }; } return a; };
  const primary = () => {
    if (op('(')) { i++; const a = expr(); i++; return a; }
    if (op('-')) { i++; return { t: 'neg', a: factor() }; }
    return tokens[i++];
  };
  return expr();
}
const WORDS = { '-': '−', '*': '×', '/': '÷', '+': '+' };

// ---------- Nodes, drivers, targets, and initiatives: the content of every change in the log ----------
export const NODES = {}, NODE_ORDER = [], FORMULAS = {}, DRIVERS = {}, TARGETS = {}, INITIATIVES = {};
export let GOAL = null;
function lnameOf(name) { return /^[A-Z][a-z]/.test(name) ? name.charAt(0).toLowerCase() + name.slice(1) : name; }
DATA.proposals.forEach((p) => p.changes.forEach((c) => {
  if (c.add_node) {
    const x = c.add_node, k = nodeKey(x.node), M = x.metric ? DATA.metrics[x.metric] : null;
    NODES[k] = { num: String(x.node), name: x.name, goal: !!x.goal, better: x.better, owner: x.owner, grain: x.grain, biz: x.definition,
      metric: x.metric || '', notMeasured: !M, needs: x.needs || '',
      f: M ? M.format : 'usd', unit: M ? M.unit : '', type: M ? M.type : '', model: M ? M.model : '', tables: M ? M.tables : '',
      incomplete: M ? M.incomplete_months || 0 : 0,
      yaml: M ? M.definition : '# No metric yet. Needs ' + (x.needs || 'data') + '.', quarterly: !!M && M.grain === 'quarter', formulaSrc: x.formula || '' };
    if (NODE_ORDER.indexOf(k) < 0) NODE_ORDER.push(k);
    if (x.goal) GOAL = k;
  }
  if (c.add_driver) {
    const [from, to] = driverEnds(c.add_driver.driver);
    DRIVERS[c.add_driver.driver] = { from, to, sign: c.add_driver.sign === '-' ? '−' : '+', stmt: c.add_driver.statement };
  }
  if (c.set_target) TARGETS[nodeKey(c.set_target.node)] = targetOf(c.set_target);
  if (c.add_initiative) {
    const x = c.add_initiative;
    INITIATIVES[x.initiative] = { name: x.name, kind: x.kind, aim: x.aim, owner: x.owner, due: x.due || '', link: x.link || '',
      moves: x.moves && x.moves.map(ref), measures: x.measures && x.measures.map(ref), fixes: x.fixes && x.fixes.map(ref), answers: x.answers && x.answers.map(ref) };
    Object.keys(INITIATIVES[x.initiative]).forEach((key) => INITIATIVES[x.initiative][key] === undefined && delete INITIATIVES[x.initiative][key]);
  }
}));
function targetOf(t) { return { v: t.value, from: monthIndex(t.from), by: monthIndex(t.by), docs: (t.docs || []).map((d) => [d.title, d.by]) }; }
Object.keys(NODES).forEach((k) => {
  const src = NODES[k].formulaSrc;
  if (!src) return;
  const tokens = tokenize(src), terms = [];
  tokens.forEach((t) => { if (t.t === 'node' && !t.lag && !terms.some((x) => x.n === t.n)) terms.push({ n: t.n, s: 1 }); });
  const words = tokens.map((t) => {
    if (t.t === 'node') return t.lag === -12 ? NODES[t.n].name + ' a year earlier' : t.lag ? lnameOf(NODES[t.n].name) + ' ' + -t.lag + ' months earlier' : lnameOf(NODES[t.n].name);
    if (t.t === 'metric') return (DATA.metrics[t.name] && DATA.metrics[t.name].label) || t.name;
    if (t.t === 'num') return String(t.v);
    return t.v === '%' ? '' : WORDS[t.v] || t.v;
  }).filter((w) => w !== '');
  const text = NODES[k].name + ' = ' + words.join(' ').replace(/\( /g, '(').replace(/ \)/g, ')');
  FORMULAS[k] = { text, terms, expr: parse(tokens) };
});

// ---------- Records written once: research and questions ----------
export const RESEARCH = {};
DATA.research.forEach((r) => {
  const a = r.author || {};
  RESEARCH[r.id] = { by: a.agent ? 'agent' : a.person, team: a.team, run: a.run, date: r.date, method: r.method, how: r.how || '', sample: r.sample || '',
    held: (r.held || []).map(ref), qs: r.questions || [], delivers: r.delivers, doc: r.link, replaces: r.replaces, caveat: r.caveat,
    tests: r.tests ? r.tests.map((t) => ({ d: t.driver, dir: t.direction, effect: t.effect, finding: t.finding })) : undefined,
    describes: r.describes ? { n: nodeKey(r.describes.node), month: monthIndex(r.describes.month), expl: r.describes.explanation, finding: r.describes.finding } : undefined };
});
export const QUESTIONS = {};
DATA.questions.forEach((q) => { QUESTIONS[q.id] = { text: q.text, by: q.asked_by, date: q.date, about: q.about.map(ref) }; });

// ---------- The proposal log, with each change in the form the replay reads ----------
function changesOf(c) {
  if (c.add_node) return [{ k: 'node', n: nodeKey(c.add_node.node) }].concat(c.add_node.formula ? [{ k: 'formula', n: nodeKey(c.add_node.node) }] : []);
  if (c.add_driver) return [{ k: 'driver', d: c.add_driver.driver }];
  if (c.set_target) return [{ k: 'target', n: nodeKey(c.set_target.node), t: targetOf(c.set_target) }];
  if (c.accept_research) return [{ k: 'accept', r: c.accept_research.research }];
  if (c.add_initiative) return [{ k: 'init', i: c.add_initiative.initiative }];
  if (c.close_initiative) return [{ k: 'close', i: c.close_initiative.initiative }];
  if (c.answer_question) { const x = c.answer_question; return [{ k: 'answer', q: x.question, state: x.state, text: x.text, cites: x.cites || [] }]; }
  if (c.rank_questions) return [{ k: 'rank', ranks: c.rank_questions }];
  throw new Error('Unknown change: ' + JSON.stringify(c));
}
export const PROPOSALS = DATA.proposals.map((p) => ({ id: p.id, origin: p.origin, proposed: p.proposed, decided: p.decided || null, status: p.status,
  decider: p.decider, title: p.title, summary: p.summary, note: p.note || '', changes: p.changes.flatMap(changesOf) }));

// ---------- Metric values ----------
export function metricValue(name, m) { const M = DATA.metrics[name]; if (!M || m < 1) return null; const v = M.values[ymOf(m)]; return v === undefined ? null : v; }
export function val(k, m) { const N = NODES[k]; if (!N || N.notMeasured || m < 1) return null; return metricValue(N.metric, m); }
// A trailing metric runs the unusual-move rule on the monthly measure it sums.
export function monthlyMeasure(k, m) {
  const M = DATA.metrics[NODES[k].metric];
  if (M && M.monthly) { const v = M.monthly[ymOf(m)]; return v === undefined ? null : v; }
  return val(k, m);
}
// Evaluates a node's formula at month m. over replaces node values (pace values, or targets). Returns null when an input is missing.
export function formulaAt(p, m, over) {
  const o = over || {};
  const ev = (e) => {
    if (e.t === 'num') return e.v;
    if (e.t === 'node') return e.lag ? val(e.n, m + e.lag) : (o[e.n] !== undefined ? o[e.n] : val(e.n, m));
    if (e.t === 'metric') return metricValue(e.name, m);
    if (e.t === 'pct') { const a = ev(e.a); return a === null ? null : a / 100; }
    if (e.t === 'neg') { const a = ev(e.a); return a === null ? null : -a; }
    const a = ev(e.a), b = ev(e.b);
    if (a === null || b === null) return null;
    return e.o === '+' ? a + b : e.o === '-' ? a - b : e.o === '*' ? a * b : a / b;
  };
  return ev(FORMULAS[p].expr);
}
// The latest month a formula's inputs other than its children reach, at month m: lags reach back, metrics sit at m.
export function formulaOtherInputsMonth(p, m) {
  let latest = -Infinity;
  const walk = (e) => { if (!e) return; if (e.t === 'node' && e.lag) latest = Math.max(latest, m + e.lag); if (e.t === 'metric') latest = Math.max(latest, m); ['a', 'b'].forEach((x) => walk(e[x])); };
  walk(FORMULAS[p].expr);
  return latest;
}
export const SPAN = Math.max(...RUNS.map((r) => r.through));
