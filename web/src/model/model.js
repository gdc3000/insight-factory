// The views' model: replays the proposal log to any step and computes what the views show, the way the
// spec's data model has it. Ported from the approved v6 mockups.
import { MONTHS, RUNS, NODES, NODE_ORDER, FORMULAS, DRIVERS, TARGETS, INITIATIVES, RESEARCH, QUESTIONS, PROPOSALS, GOAL, SPAN,
  val, monthlyMeasure, formulaAt, formulaOtherInputsMonth, ymOf } from './load.js';
export { MONTHS, RUNS, NODES, NODE_ORDER, FORMULAS, DRIVERS, TARGETS, INITIATIVES, RESEARCH, QUESTIONS, PROPOSALS, GOAL, SPAN, val };

// ---------- Calendar: month 1 is the first month of data ----------
export function monthName(m, short) { const [y, mo] = ymOf(m).split('-').map(Number), n = MONTHS[mo - 1]; return (short ? n.slice(0, 3) : n) + ' ' + y; }
export function monthOnly(m) { return MONTHS[Number(ymOf(m).split('-')[1]) - 1]; }
export function dshow(iso) { const p = iso.split('-').map(Number); return MONTHS[p[1] - 1].slice(0, 3) + ' ' + p[2] + ', ' + p[0]; }
export function dlong(iso) { const p = iso.split('-').map(Number); return MONTHS[p[1] - 1] + ' ' + p[2] + ', ' + p[0]; }
export function ymShow(ym) { const p = ym.split('-').map(Number); return MONTHS[p[1] - 1] + ' ' + p[0]; }
// Code sets each piece of research's rung from its method.
export const METHOD_RUNG = { 'Correlation': 1, 'Interviews': 1, 'Comparison within groups': 2, 'Partial correlation': 2, 'Regression with controls': 2,
  'Difference in differences': 3, 'Regression discontinuity': 3, 'Randomized experiment': 4, 'Description': 0 };
// Run 1's data-lands step would show an empty tree, so the picker starts each run's data step from run 2.
export const DATA_STEP_FROM_RUN = 2;

// ====================================================================================
// Computed
// ====================================================================================
export const LEVELS = ['untested', 'observed', 'adjusted', 'quasi-experiment', 'experiment'];
export const WORD = { untested: 'Untested', observed: 'Rationale', adjusted: 'Promising', 'quasi-experiment': 'Moderate', experiment: 'Strong', against: 'Not supported', definition: 'By definition' };
export const RWORD = ['Untested', 'Rationale', 'Promising', 'Moderate', 'Strong'];
export const RHOW = ['', 'Correlation or interviews', 'Holds with controls', 'Natural experiment', 'Randomized experiment'];
export const RAMP = ['#9AA0A8', '#9CB4EA', '#5E86DD', '#3463CF', '#1D44A8'];
export const AGAINST = '#D9480F';
export const MECH = '#2B3038';

export function nodeOf(id) { return NODES[id]; }
export function lname(k) { const n = NODES[k].name; return /^[A-Z][a-z]/.test(n) ? n.charAt(0).toLowerCase() + n.slice(1) : n; }
export function driverName(d) { return d; }
export function defLinks() { const out = []; Object.keys(FORMULAS).forEach((p) => FORMULAS[p].terms.forEach((t) => out.push({ id: 'l' + NODES[t.n].num + '_' + NODES[p].num, from: t.n, to: p }))); return out; }
export const DEF_LINKS = defLinks();
export function rungOf(r) { return METHOD_RUNG[RESEARCH[r].method]; }

// ---------- Values ----------
// A node's latest complete month at a data cut: a quarter at its last month, and a metric whose last months aren't
// complete yet (a conversion window, such as onboarding within 14 days) stops before them.
export function lastMonth(k, L) { if (!L) return 0; if (NODES[k].quarterly) return L - (L % 3); return L - NODES[k].incomplete; }
// Formats come from the metric layer: usd in $M, pct in percent, and number.
export function fmt(k, v, plain) {
  const N = NODES[k];
  if (v === null || v === undefined) return '—';
  if (N.f === 'usd') return '$' + v.toFixed(1) + 'M';
  if (N.f === 'pct') return v.toFixed(1) + '%';
  return v.toFixed(2);
}
// A scale such as 1-5 reads as "of 5" beside a value and as points in a gap.
const SCALE_UNIT = /^\s*\d+\s*-\s*(\d+)\s*$/;
export function unitText(k) { const u = NODES[k].unit || '', m = SCALE_UNIT.exec(u); return m ? 'of ' + m[1] : u; }
export function fmtWithUnit(k, v) { const s = fmt(k, v), u = unitText(k); return u ? s + ' ' + u : s; }
export function fmtTarget(k, v) {
  const N = NODES[k];
  if (N.f === 'usd') return '$' + (Number.isInteger(v) ? v : v.toFixed(1)) + 'M';
  if (N.f === 'pct') return v + '%';
  return v.toFixed(1);
}
export function fmtGap(k, g) {
  const N = NODES[k], a = Math.abs(g);
  if (N.f === 'usd') return '$' + (a < 0.095 ? a.toFixed(2) : a.toFixed(1)) + 'M';
  if (N.f === 'pct') return a.toFixed(1) + ' pts';
  const u = SCALE_UNIT.test(N.unit || '') ? 'points' : N.unit;
  return a.toFixed(2) + (u ? ' ' + u : '');
}
export function fmtChange(k, d) {
  const N = NODES[k], a = Math.abs(d);
  if (N.f === 'usd') return '$' + a.toFixed(2) + 'M';
  if (N.f === 'pct') return a.toFixed(1) + ' pts';
  return a.toFixed(2);
}

// ---------- Steps: each date with an approved proposal, plus a step for each run's data ----------
export function runAt(date) { let r = null; RUNS.forEach((x) => { if (x.landed <= date) r = x; }); return r; }
export const STEPS = (function () {
  const dates = [];
  PROPOSALS.forEach((p) => { if (p.status === 'approved' && dates.indexOf(p.decided) < 0) dates.push(p.decided); });
  const steps = dates.map((d) => ({ date: d, kind: 'decisions', run: runAt(d).id,
    review: PROPOSALS.some((p) => p.status === 'approved' && p.decided === d && p.decider === 'Leadership') }));
  RUNS.forEach((r) => { if (r.id >= DATA_STEP_FROM_RUN) steps.push({ date: r.landed, kind: 'data', run: r.id, review: false }); });
  steps.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : (a.kind === 'data' ? -1 : 1)));
  steps.forEach((s, i) => { s.i = i; s.label = dshow(s.date); });
  return steps;
})();
export const LAST = STEPS.length - 1;

// ---------- Replay the log to a step ----------
export const STATE_CACHE = {};
export function stateAt(si) {
  if (STATE_CACHE[si]) return STATE_CACHE[si];
  const st = STEPS[si], date = st.date;
  const run = runAt(date);
  const S = { si: si, step: st, date: date, through: run ? run.through : 0, run: run ? run.id : 0,
    nodes: {}, formulas: {}, targets: {}, drivers: {}, accepted: {}, inits: {}, closed: {}, answers: {}, ranks: {}, pending: [], approved: [] };
  PROPOSALS.forEach((p) => {
    const done = p.status === 'approved' && p.decided <= date;
    const open = !done && p.status !== 'rejected' && p.proposed <= date && !(st.kind === 'data' && p.proposed >= date);
    if (open) S.pending.push(p);
    if (!done) return;
    S.approved.push(p);
    p.changes.forEach((c) => {
      if (c.k === 'node') S.nodes[c.n] = p;
      if (c.k === 'formula') S.formulas[c.n] = p;
      if (c.k === 'target') S.targets[c.n] = Object.assign({ p: p, decided: p.decided, decider: p.decider }, c.t);
      if (c.k === 'driver') S.drivers[c.d] = p;
      if (c.k === 'accept') S.accepted[c.r] = p;
      if (c.k === 'init') S.inits[c.i] = p;
      if (c.k === 'close') S.closed[c.i] = p;
      if (c.k === 'answer') S.answers[c.q] = Object.assign({ p: p, date: p.decided }, c);
      if (c.k === 'rank') Object.assign(S.ranks, c.ranks);
    });
  });
  S.asked = Object.keys(QUESTIONS).filter((q) => QUESTIONS[q].date <= date);
  STATE_CACHE[si] = S;
  return S;
}
export function pendingChanges(S, pred) { const out = []; S.pending.forEach((p) => p.changes.forEach((c) => { if (pred(c)) out.push({ p: p, c: c }); })); return out; }

// ---------- Research and levels ----------
export function current(S) { const ids = Object.keys(S.accepted); return ids.filter((r) => !ids.some((x) => RESEARCH[x].replaces === r)); }
export function researchFor(d, S) { return current(S).filter((r) => (RESEARCH[r].tests || []).some((t) => t.d === d)); }
export function testOf(r, d) { return (RESEARCH[r].tests || []).find((t) => t.d === d); }
export function level(d, S) {
  if (!S.drivers[d]) return null;
  let f = 0, a = 0, n = 0;
  researchFor(d, S).forEach((r) => { const t = testOf(r, d), g = rungOf(r); n++; if (t.dir === 'for') f = Math.max(f, g); if (t.dir === 'against') a = Math.max(a, g); });
  if (!f && !a) return { key: 'untested', rung: 0, dir: 'none', n: n };
  if (a && a >= f) return { key: 'against', rung: a, dir: 'against', n: n };
  return { key: LEVELS[f], rung: f, dir: 'for', n: n };
}
export function strongest(d, S) {
  const v = level(d, S); if (!v || v.key === 'untested') return null;
  let best = null;
  researchFor(d, S).forEach((r) => { const t = testOf(r, d); if ((t.dir === 'against') === (v.dir === 'against') && t.dir !== 'inconclusive') { if (!best || rungOf(r) >= rungOf(best)) best = r; } });
  return best;
}
export function levelColor(v) { if (!v || v.key === 'untested') return RAMP[0]; if (v.dir === 'against') return AGAINST; return RAMP[v.rung]; }
export function dots(v) { const c = v.dir === 'against' ? AGAINST : RAMP[v.rung]; return [1, 2, 3, 4].map((i) => (i <= v.rung ? { bg: c, bd: c } : { bg: '#FFFFFF', bd: '#B9BEC6' })); }
export function chip(v) {
  if (!v) return { label: 'Proposed', fg: '#4A5058', bg: '#FFFFFF', bd: '#9AA0A8', dots: [], hasDots: false };
  if (v.key === 'definition') return { label: 'By definition', fg: '#16181D', bg: '#E9EBEE', bd: '#E9EBEE', dots: [], hasDots: false };
  if (v.key === 'untested') return { label: 'Untested', fg: '#4A5058', bg: '#FFFFFF', bd: '#D5D8DE', dots: dots(v), hasDots: true };
  if (v.key === 'against') return { label: 'Not supported', fg: '#A33608', bg: '#FFFFFF', bd: '#F2C4AE', dots: dots(v), hasDots: true };
  return { label: WORD[v.key], fg: '#1B48B0', bg: '#FFFFFF', bd: '#C5D4F5', dots: dots(v), hasDots: true };
}
export function researchChip(r, d) {
  const g = rungOf(r), t = d ? testOf(r, d) : null;
  if (!g) return { label: 'Fact finding', fg: '#4A5058', bg: '#F2F3F5', bd: '#E3E5E9', dots: [], hasDots: false };
  const ag = t && t.dir === 'against', inc = t && t.dir === 'inconclusive';
  const c = chip({ key: LEVELS[g], rung: g, dir: ag ? 'against' : 'for' });
  if (ag) { c.label = RWORD[g] + ', against'; c.fg = '#A33608'; c.bd = '#F2C4AE'; }
  // Inconclusive research supports nothing, so its chip stays neutral grey whatever its rung.
  if (inc) { c.label = RWORD[g] + ', inconclusive'; c.fg = '#4A5058'; c.bd = '#D5D8DE'; c.dots = c.dots.map((x) => (x.bg === '#FFFFFF' ? x : { bg: RAMP[0], bd: RAMP[0] })); }
  if (!ag) c.label = c.label.replace('Untested', RWORD[g]);
  if (!ag && !inc) c.label = RWORD[g];
  return c;
}
export function authorText(r) { const R = RESEARCH[r]; return R.by === 'agent' ? 'The agent, run ' + R.run : R.by + (R.team ? ', ' + R.team : ''); }
export function heldText(r) { return (RESEARCH[r].held || []).map((h) => (NODES[h] ? NODES[h].num + ' ' + lname(h) : h)); }

// ---------- Pace ----------
export function paceOf(k, S) {
  const T = S.targets[k], L = lastMonth(k, S.through), N = NODES[k];
  if (!T || !L || N.notMeasured) return null;
  const up = N.better === 'up', start = val(k, T.from);
  if (L >= T.by) {
    const v = val(k, T.by), g = up ? v - T.v : T.v - v;
    return { after: true, status: g >= 0 ? 'met' : 'missed', gap: g, paceValue: T.v, latest: v, month: T.by, start: start, T: T };
  }
  const pv = start + (T.v - start) * (L - T.from) / (T.by - T.from), v = val(k, L), g = up ? v - pv : pv - v;
  return { after: false, status: g >= 0 ? 'on' : 'behind', gap: g, paceValue: pv, latest: v, month: L, start: start, T: T };
}
export const PACE_WORD = { on: 'On pace', behind: 'Behind pace', met: 'Met', missed: 'Missed' };
export const PACE_STYLE = {
  on: { g: '✓', fg: '#1A7F4B', bg: '#E8F5EE', bd: '#B7E0C8' }, met: { g: '✓', fg: '#1A7F4B', bg: '#E8F5EE', bd: '#B7E0C8' },
  behind: { g: '!', fg: '#8A5A00', bg: '#FFF4D6', bd: '#EBCB80' }, missed: { g: '×', fg: '#B42318', bg: '#FDECEA', bd: '#F2C1BB' }
};
export function paceText(k, p) {
  if (!p) return '';
  if (p.after) return (p.status === 'met' ? 'Met by ' : 'Missed by ') + fmtGap(k, p.gap);
  return fmtGap(k, p.gap) + (p.status === 'on' ? ' ahead of pace' : ' behind pace');
}
export function paceView(k, S) {
  const p = paceOf(k, S);
  if (!p) return { has: false };
  const st = PACE_STYLE[p.status];
  return { has: true, status: p.status, word: PACE_WORD[p.status], text: paceText(k, p), short: p.after ? 'by ' + fmtGap(k, p.gap) : fmtGap(k, p.gap) + (p.status === 'on' ? ' ahead' : ' behind'), g: st.g, fg: st.fg, bg: st.bg, bd: st.bd, bd: st.bd,
    target: (NODES[k].better === 'down' ? 'At most ' : '') + fmtTarget(k, p.T.v) + ' by ' + monthName(p.T.by),
    from: monthName(p.T.from), good: p.status === 'on' || p.status === 'met', p: p };
}

// ---------- Unusual moves ----------
export function median(a) { const s = a.slice().sort((x, y) => x - y), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; }
export function movesOf(k, S) {
  const N = NODES[k], L = lastMonth(k, S.through);
  if (N.notMeasured || !L) return { list: [], tooLittle: false, measured: !N.notMeasured };
  if (N.quarterly) return { list: [], tooLittle: true, measured: true };
  const d = {}, list = [];
  for (let m = 2; m <= L; m++) d[m] = monthlyMeasure(k, m) - monthlyMeasure(k, m - 1);
  for (let t = 14; t <= L; t++) {
    const past = []; for (let m = 2; m < t; m++) past.push(d[m]);
    const med = median(past), spread = 1.4826 * median(past.map((x) => Math.abs(x - med)));
    if (Math.abs(d[t] - med) > 3 * spread) list.push({ n: k, month: t, change: d[t], med: med, spread: spread, up: d[t] > med });
  }
  return { list: list, tooLittle: false, measured: true };
}
export function moveExplanation(k, month, S) {
  const acc = current(S).find((r) => RESEARCH[r].describes && RESEARCH[r].describes.n === k && RESEARCH[r].describes.month === month);
  const pend = pendingChanges(S, (c) => c.k === 'accept' && RESEARCH[c.r].describes && RESEARCH[c.r].describes.n === k && RESEARCH[c.r].describes.month === month);
  return { r: acc || null, pending: pend.length ? pend[0].c.r : null };
}
export function fixDelivered(k, S) { return Object.keys(S.closed).some((i) => (INITIATIVES[i].fixes || []).indexOf(k) >= 0); }
export function moveState(mv, S) {
  const ex = moveExplanation(mv.n, mv.month, S);
  if (ex.r) {
    const e = RESEARCH[ex.r].describes.expl;
    if (e === 'data') return fixDelivered(mv.n, S) ? 'fixed' : 'data';
    if (e === 'business') return 'cleared';
    return 'open';
  }
  return ex.pending ? 'proposed' : 'open';
}
export const MOVE_STYLE = { fg: '#3D4350', bg: '#EEF0F3', bd: '#C9CDD4' };
// A data issue is known bad data, not a direction, so it can carry a caution color; unexplained moves stay neutral.
export const DATA_STYLE = { fg: '#8A4B00', bg: '#FDF1DC', bd: '#E8C27A' };
export function moveStyle(st) { return st === 'data' ? DATA_STYLE : MOVE_STYLE; }
export function moveTip(mv, st, S) {
  const ex = moveExplanation(mv.n, mv.month, S), r = ex.r || ex.pending, R = r ? RESEARCH[r] : null;
  const cause = R ? R.describes.finding.split('. ')[0].replace(/\.$/, '') + '.' : '';
  let status = 'No explanation yet. It’s on the learning agenda.';
  if (st === 'proposed') status = 'The agent has an explanation waiting for review.';
  if (st === 'data') {
    const fx = Object.keys(INITIATIVES).find((i) => (INITIATIVES[i].fixes || []).indexOf(mv.n) >= 0 && S.inits[i]);
    status = fx ? 'Clears when “' + INITIATIVES[fx].name + '” is done, due ' + ymShow(INITIATIVES[fx].due) + '.' : 'Clears when a data initiative fixes it.';
  }
  return [moveSentence(mv)].concat(cause ? [cause] : [], [status]);
}
export function moveBadge(k, S) {
  const mv = movesOf(k, S).list;
  for (let i = mv.length - 1; i >= 0; i--) {
    const st = moveState(mv[i], S);
    if (st === 'cleared' || st === 'fixed') continue;
    const word = st === 'data' ? 'Data issue' : st === 'proposed' ? 'Proposed' : (mv[i].up ? 'Unusual jump' : 'Unusual drop');
    const sy = moveStyle(st);
    return { has: true, word: word, state: st, mv: mv[i], fg: sy.fg, bg: sy.bg, bd: sy.bd, tip: moveTip(mv[i], st, S) };
  }
  return { has: false, word: '' };
}
export function moveSentence(mv) {
  const N = NODES[mv.n], bound = Math.abs(mv.med) + 3 * mv.spread;
  return N.name + (mv.change >= 0 ? ' rose ' : ' fell ') + fmtChange(mv.n, mv.change) + ' in ' + monthName(mv.month) + '. It rarely moves more than ' + fmtChange(mv.n, bound) + ' in a month.';
}

// ---------- Formulas: reconciliation, add-up, and the constraint chain ----------
export function reconcile(p, S) {
  const L = S.through; if (!L || !S.formulas[p]) return null;
  let first = 1; while (first <= L && formulaAt(p, first) === null) first++;
  const res = {};
  let off = 0;
  for (let m = first; m <= L; m++) { res[m] = formulaAt(p, m) - val(p, m); if (!off && Math.abs(res[m]) > 0.005) off = m; }
  if (!off) return { ok: true, text: 'The parts add up to ' + lname(p) + ' every month.' };
  const per = (res[L] - (off > first ? res[off - 1] : 0)) / (L - off + 1);
  return { ok: false, off: off, per: per, text: 'The parts add up through ' + monthName(off - 1) + ', then run $' + Math.abs(per).toFixed(1) + 'M a month ' + (per > 0 ? 'over ' : 'under ') + lname(p) + '.' };
}
export function addUp(p, S) {
  const T = S.targets[p]; if (!T || !S.formulas[p]) return null;
  const kids = FORMULAS[p].terms.map((t) => t.n);
  if (!kids.every((n) => S.targets[n] && S.targets[n].by === T.by)) return null;
  if (formulaOtherInputsMonth(p, T.by) > T.from) return null;
  const over = {}; kids.forEach((n) => { over[n] = S.targets[n].v; });
  const implied = formulaAt(p, T.by, over); if (implied === null) return null;
  const gap = implied - T.v, nums = andList(kids.map((n) => NODES[n].num));
  if (Math.abs(gap) < 0.05) return { ok: true, text: 'Targets on ' + nums + ' add up to the ' + lname(p) + ' target.' };
  return { ok: false, implied: implied, gap: gap,
    text: 'Targets on ' + nums + ' add up to ' + fmtTarget(p, Math.round(implied * 10) / 10) + ', ' + fmtGap(p, gap) + ' ' + (gap < 0 ? 'short of' : 'over') + ' the ' + fmtTarget(p, T.v) + ' target.' };
}
export function andList(xs) { return xs.length < 3 ? xs.join(' and ') : xs.slice(0, -1).join(', ') + ', and ' + xs[xs.length - 1]; }
export function chainAt(S) {
  const L = S.through; if (!L || !S.nodes[GOAL]) return null;
  const nodes = [GOAL], links = [];
  let cur = GOAL, firstCost = null;
  while (S.formulas[cur]) {
    const kids = FORMULAS[cur].terms.filter((t) => S.targets[t.n] && paceOf(t.n, S));
    if (!kids.length) break;
    const base = formulaAt(cur, L), up = NODES[cur].better === 'up';
    let best = null;
    kids.forEach((t) => { const over = {}; over[t.n] = paceOf(t.n, S).paceValue; const alt = formulaAt(cur, L, over), cost = up ? alt - base : base - alt; if (!best || cost > best.cost) best = { n: t.n, cost: cost }; });
    if (!firstCost) firstCost = best;
    links.push('l' + NODES[best.n].num + '_' + NODES[cur].num);
    nodes.push(best.n); cur = best.n;
  }
  if (nodes.length < 2) return null;
  const k = nodes[1], p = paceOf(k, S);
  return { nodes: nodes, links: links, first: k, cost: firstCost.cost, text: 'Biggest gap: ' + lname(k) + ', ' + paceText(k, p).replace(/^Missed by/, 'missed by').replace(/^Met by/, 'met by') };
}
export function onChain(S) {
  const ch = chainAt(S), nodes = {}, drivers = {};
  if (!ch) return { nodes: nodes, drivers: drivers, links: {} };
  ch.nodes.forEach((n) => { nodes[n] = true; });
  let grew = true; const reach = Object.assign({}, nodes);
  while (grew) {
    grew = false;
    Object.keys(S.drivers).forEach((d) => { if (!drivers[d] && reach[DRIVERS[d].to]) { drivers[d] = true; if (!reach[DRIVERS[d].from]) { reach[DRIVERS[d].from] = true; } grew = true; } });
  }
  const links = {}; ch.links.forEach((l) => { links[l] = true; });
  return { nodes: nodes, drivers: drivers, links: links, chain: ch };
}

// ---------- What a target or initiative rests on ----------
export function weakScore(d, S) { const v = level(d, S); if (!v) return 1; if (v.key === 'against') return 0; return 1 + v.rung; }
export function pathsToGoal(k, S) {
  const out = [];
  const walk = (n, path, ds) => {
    if (n === GOAL) { out.push({ path: path, drivers: ds }); return; }
    DEF_LINKS.forEach((l) => { if (l.from === n && S.formulas[l.to]) walk(l.to, path.concat([l.to]), ds); });
    Object.keys(S.drivers).forEach((d) => { if (DRIVERS[d].from === n) walk(DRIVERS[d].to, path.concat([DRIVERS[d].to]), ds.concat([d])); });
  };
  walk(k, [k], []);
  return out;
}
export function restsOn(k, S) {
  if (k === GOAL) return null;
  const paths = pathsToGoal(k, S); if (!paths.length) return null;
  let best = null;
  paths.forEach((p) => {
    let w = null; p.drivers.forEach((d) => { if (!w || weakScore(d, S) < weakScore(w, S)) w = d; });
    const score = w ? weakScore(w, S) : 99;
    if (!best || score > best.score || (score === best.score && p.path.length < best.p.path.length)) best = { p: p, w: w, score: score };
  });
  const pathText = best.p.path.map((n) => NODES[n].num).join('→');
  if (!best.w) return { path: pathText, drivers: [], weakest: null, against: false, text: 'Adds up to the goal by definition, through ' + pathText + '.' };
  const v = level(best.w, S), ag = v.key === 'against';
  return { path: pathText, drivers: best.p.drivers, weakest: best.w, against: ag, level: v,
    text: ag ? 'Rests on ' + driverName(best.w) + ', which is not supported.' : 'Rests on ' + pathText + ', weakest at ' + driverName(best.w) + ' (' + WORD[v.key].toLowerCase() + ').' };
}

// ---------- Initiatives ----------
export function initTouches(i) { const I = INITIATIVES[i]; return (I.moves || []).concat(I.measures || [], I.fixes || [], I.answers || []); }
export function delivered(i, S) {
  if (S.closed[i]) return true;
  const I = INITIATIVES[i];
  if (I.kind === 'research') return current(S).some((r) => RESEARCH[r].delivers === i) || Object.keys(S.accepted).some((r) => RESEARCH[r].delivers === i);
  return false;
}
export function initView(i, S) {
  const I = INITIATIVES[i], done = delivered(i, S);
  const node = (I.moves || I.measures || I.fixes || [])[0];
  let rests = null;
  if (I.kind === 'business' && node) rests = restsOn(node, S);
  const what = I.kind === 'business' ? 'Moves ' + (I.moves || []).map((n) => NODES[n].num + ' ' + lname(n)).join(', ')
    : I.kind === 'data' ? (I.measures ? 'Makes ' + I.measures.map((n) => NODES[n].num + ' ' + lname(n)).join(', ') + ' measurable' : 'Fixes ' + I.fixes.map((n) => NODES[n].num + ' ' + lname(n)).join(', '))
    : 'Answers ' + I.answers.map((x) => (DRIVERS[x] ? driverName(x) : x)).join(' and ');
  return { id: i, name: I.name, kind: I.kind, kindLabel: I.kind === 'business' ? 'Business' : I.kind === 'data' ? 'Data' : 'Research', aim: I.aim, owner: I.owner,
    due: I.due ? 'Due ' + ymShow(I.due) : 'No due date', link: I.link, done: done, state: done ? 'Delivered' : 'Open', what: what,
    rests: rests ? rests.text : '', hasRests: !!rests && rests.drivers.length > 0, warn: !!rests && rests.against, wfg: rests && rests.against ? '#A33608' : '#4A5058' };
}
export function initsFor(id, S) {
  return Object.keys(S.inits).filter((i) => initTouches(i).indexOf(id) >= 0).map((i) => initView(i, S));
}

// ---------- The agent's queue ----------
export function openRank(id, S) {
  let r = Infinity;
  S.asked.forEach((q) => { const A = S.answers[q]; if (A && A.state === 'answered') return; if (QUESTIONS[q].about.indexOf(id) >= 0 && S.ranks[q]) r = Math.min(r, S.ranks[q]); });
  return r;
}
// The run the agent works next: the current one while its data has landed and the agent hasn't run.
export function nextRun(S) { const R = RUNS.find((r) => r.id === S.run); return S.date < R.date ? S.run : S.run + 1; }
export function queueAt(S) {
  const C = onChain(S);
  const testable = Object.keys(S.drivers).filter((d) => !NODES[DRIVERS[d].from].notMeasured && !NODES[DRIVERS[d].to].notMeasured);
  const key = (d) => [C.drivers[d] ? 0 : 1, openRank(d, S), level(d, S).rung];
  testable.sort((a, b) => { const x = key(a), y = key(b); for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] - y[i]; return NODE_ORDER.indexOf(DRIVERS[a].to) - NODE_ORDER.indexOf(DRIVERS[b].to); });
  const items = testable.map((d) => ({ kind: 'driver', id: d, chain: !!C.drivers[d] }));
  const moves = [];
  Object.keys(S.nodes).forEach((k) => movesOf(k, S).list.forEach((mv) => { const ex = moveExplanation(k, mv.month, S); if (!ex.r && !ex.pending) moves.push(mv); }));
  moves.filter((mv) => C.nodes[mv.n]).reverse().forEach((mv) => items.unshift({ kind: 'node', id: mv.n, move: mv, chain: true }));
  moves.filter((mv) => !C.nodes[mv.n]).forEach((mv) => {
    const at = items.findIndex((x) => x.kind === 'driver' && (DRIVERS[x.id].from === mv.n || DRIVERS[x.id].to === mv.n));
    const it = { kind: 'node', id: mv.n, move: mv, chain: false };
    if (at < 0) items.push(it); else items.splice(at, 0, it);
  });
  return items.map((x) => Object.assign(x, { label: x.kind === 'node' ? NODES[x.id].num + ' ' + NODES[x.id].name : driverName(x.id),
    why: x.kind === 'node' ? (x.move.up ? 'Unusual jump in ' : 'Unusual drop in ') + monthName(x.move.month) : (level(x.id, S) ? WORD[level(x.id, S).key] : '') }));
}

// ---------- Questions ----------
export function questionView(q, S) {
  const Q = QUESTIONS[q], A = S.answers[q] || null, C = onChain(S), queue = queueAt(S);
  const state = A ? A.state : 'open';
  const about = Q.about;
  const waiting = about.some((x) => (NODES[x] && NODES[x].notMeasured) || (DRIVERS[x] && NODES[DRIVERS[x].from].notMeasured));
  const planned = Object.keys(S.inits).filter((i) => INITIATIVES[i].kind === 'research' && !delivered(i, S) && INITIATIVES[i].answers.some((x) => x === q || about.indexOf(x) >= 0));
  const upNext = state !== 'answered' && queue.some((it) => about.indexOf(it.id) >= 0);
  let newer = false;
  if (A) {
    const at = STEPS.find((st) => st.kind === 'decisions' && st.date === A.date), SA = at ? stateAt(at.i) : null;
    const lvKey = (d, X) => { const v = level(d, X); return v ? v.key + v.dir : ''; };
    about.forEach((x) => { if (DRIVERS[x] && SA && researchFor(x, S).some((r) => S.accepted[r].decided > A.date) && lvKey(x, S) !== lvKey(x, SA)) newer = true; });
  }
  let strength = '';
  if (A) {
    let g = -1; A.cites.forEach((r) => { g = Math.max(g, rungOf(r)); });
    strength = g > 0 ? RWORD[g] : 'Fact finding';
  }
  const chainHit = about.some((x) => C.nodes[x] || C.drivers[x] || (DRIVERS[x] && C.nodes[DRIVERS[x].to]));
  const pendAns = pendingChanges(S, (c) => c.k === 'answer' && c.q === q).length > 0;
  const flags = [];
  if (pendAns) flags.push('Answer proposed');
  if (waiting) flags.push('Waiting on data');
  if (planned.length) flags.push('Research planned');
  if (upNext && !waiting) flags.push('Up next');
  if (newer) flags.push('New research');
  return { q: q, text: Q.text, askedBy: Q.by === 'data' ? 'Asked by the data' : 'Asked by ' + Q.by, byData: Q.by === 'data', asked: dshow(Q.date),
    state: state, stateWord: state === 'answered' ? 'Answered' : state === 'partly' ? 'Partly answered' : 'Open', answer: A ? A.text : '', answered: A ? dshow(A.date) : '',
    cites: A ? A.cites : [], strength: strength, rank: S.ranks[q] || 0, chain: chainHit, flags: flags, planned: planned, upNext: upNext && !waiting, about: about };
}
export function questionsAt(S, filter) {
  const qs = S.asked.filter((q) => !filter || QUESTIONS[q].about.some(filter)).map((q) => questionView(q, S));
  const open = qs.filter((x) => x.state !== 'answered'), done = qs.filter((x) => x.state === 'answered');
  const ev = (x) => { let g = 0; x.about.forEach((d) => { if (DRIVERS[d]) { const v = level(d, S); if (v) g = Math.max(g, v.rung); } }); return g; };
  open.sort((a, b) => (a.chain === b.chain ? 0 : a.chain ? -1 : 1) || (a.rank || 99) - (b.rank || 99) || ev(a) - ev(b) || (a.q < b.q ? -1 : 1));
  done.sort((a, b) => (a.answered < b.answered ? 1 : -1));
  return { open: open, done: done, all: open.concat(done) };
}

// ---------- History: every decision that touched an item ----------
export function touches(c, id) {
  if (c.k === 'node' || c.k === 'formula' || c.k === 'target') return c.n === id;
  if (c.k === 'driver') return c.d === id || DRIVERS[c.d].from === id || DRIVERS[c.d].to === id;
  if (c.k === 'accept') { const R = RESEARCH[c.r]; if (R.describes) return R.describes.n === id; return R.tests.some((t) => t.d === id || DRIVERS[t.d].from === id || DRIVERS[t.d].to === id); }
  if (c.k === 'init' || c.k === 'close') return initTouches(c.i).indexOf(id) >= 0 || c.i === id;
  if (c.k === 'answer') return c.q === id || QUESTIONS[c.q].about.indexOf(id) >= 0;
  if (c.k === 'rank') return !!c.ranks[id];
  return false;
}
export function changeText(c, id) {
  if (c.k === 'node') return NODES[c.n].goal ? 'Set as the goal' : 'Added to the tree' + (NODES[c.n].notMeasured ? ', no data yet' : '');
  if (c.k === 'formula') return FORMULAS[c.n].text;
  if (c.k === 'target') { const T = c.t; return 'Target ' + (NODES[c.n].better === 'down' ? 'at most ' : '') + fmtTarget(c.n, T.v) + ' by ' + monthName(T.by); }
  if (c.k === 'driver') return driverName(c.d) + ' added: ' + DRIVERS[c.d].stmt;
  if (c.k === 'accept') { const R = RESEARCH[c.r]; if (R.describes) return 'Fact finding: ' + R.describes.finding; const t = R.tests[0]; return driverName(t.d) + ': ' + t.finding + (R.replaces ? ' (rerun of ' + R.replaces + ')' : ''); }
  if (c.k === 'init') return INITIATIVES[c.i].name + ' linked';
  if (c.k === 'close') return INITIATIVES[c.i].name + ' delivered';
  if (c.k === 'answer') return c.q + (c.state === 'partly' ? ' partly answered' : ' answered') + ': ' + c.text;
  if (c.k === 'rank') return 'Learning agenda ranked: ' + Object.keys(c.ranks).sort((a, b) => c.ranks[a] - c.ranks[b]).join(', ');
  return '';
}
export const CHANGE_TYPE = { node: 'Added', formula: 'Formula', target: 'Target', driver: 'Driver', accept: 'Research', init: 'Initiative', close: 'Initiative', answer: 'Question', rank: 'Question' };
export function historyFor(id, S) {
  const rows = [];
  PROPOSALS.forEach((p) => {
    const done = p.status === 'approved' && p.decided <= S.date, open = S.pending.indexOf(p) >= 0;
    if (!done && !open) return;
    p.changes.forEach((c) => {
      if (id && !touches(c, id)) return;
      if (!id && c.k === 'node' && !NODES[c.n].goal) return;
      rows.push({ date: done ? p.decided : p.proposed, sort: (done ? p.decided : p.proposed) + (done ? '1' : '0'), type: CHANGE_TYPE[c.k], ref: c.r || c.q || c.i || (c.d ? driverName(c.d) : ''), text: changeText(c, id),
        who: done ? (p.decider === 'Leadership' ? 'Leadership review' : p.decider) : 'Proposed', proposed: !done, pid: p.id });
    });
  });
  STEPS.forEach((st) => {
    if (st.kind !== 'data' || st.date > S.date) return;
    const S2 = stateAt(st.i);
    Object.keys(S2.nodes).forEach((k) => {
      if (id && id !== k) return;
      movesOf(k, S2).list.forEach((mv) => { if (mv.month > RUNS[st.run - 2].through) rows.push({ date: st.date, sort: st.date + '0', type: 'Data', ref: NODES[k].num, text: (mv.up ? 'Unusual jump in ' : 'Unusual drop in ') + monthName(mv.month), who: 'The data', proposed: false }); });
    });
  });
  S.asked.forEach((q) => { if (!id || id === q || QUESTIONS[q].about.indexOf(id) >= 0) rows.push({ date: QUESTIONS[q].date, sort: QUESTIONS[q].date + '0', type: 'Question', ref: q, text: q + ' asked: ' + QUESTIONS[q].text, who: QUESTIONS[q].by === 'data' ? 'The data' : QUESTIONS[q].by, proposed: false }); });
  rows.sort((a, b) => (a.sort < b.sort ? 1 : a.sort > b.sort ? -1 : 0));
  return rows.map((r) => Object.assign(r, { dateText: dshow(r.date) }));
}

// ---------- Chart geometry shared by every chart: x runs from month 1 to the last run's data cut ----------
export function chartGeom(k, S, H, PAD) {
  const N = NODES[k], L = lastMonth(k, S.through);
  if (N.notMeasured || !L) return { measured: false };
  const months = []; for (let m = 1; m <= L; m++) if (val(k, m) !== null) months.push(m);
  const pts = months.map((m) => [m, val(k, m)]);
  const T = S.targets[k] || null, P = T ? paceOf(k, S) : null;
  const ys = pts.map((p) => p[1]).concat(T ? [T.v, val(k, T.from)] : []);
  const mn = Math.min.apply(null, ys), mx = Math.max.apply(null, ys), rg = (mx - mn) || 1;
  const sv = pts.map((p) => p[1]), smn = Math.min.apply(null, sv), smx = Math.max.apply(null, sv);
  const lo = mn - rg * 0.12, hi = mx + rg * 0.12;
  const x = (m) => ((m - 1) / (SPAN - 1)) * 1000, y = (v) => PAD + (1 - (v - lo) / (hi - lo)) * (H - 2 * PAD);
  const line = pts.map((p, i) => (i ? 'L' : 'M') + x(p[0]).toFixed(1) + ' ' + y(p[1]).toFixed(1)).join(' ');
  const last = pts[pts.length - 1];
  const mv = movesOf(k, S).list.map((v) => ({ m: v.month, xp: (x(v.month) / 10).toFixed(2), yv: y(val(k, v.month)).toFixed(1), mv: v, state: moveState(v, S) }));
  return { measured: true, line: line, area: line + ' L' + x(last[0]).toFixed(1) + ' ' + H + ' L' + x(pts[0][0]).toFixed(1) + ' ' + H + ' Z',
    endXp: (x(last[0]) / 10).toFixed(2), endY: y(last[1]).toFixed(1),
    hasPace: !!T, pace: T ? 'M' + x(T.from).toFixed(1) + ' ' + y(val(k, T.from)).toFixed(1) + ' L' + x(T.by).toFixed(1) + ' ' + y(T.v).toFixed(1) : '',
    tXp: T ? (x(T.by) / 10).toFixed(2) : 0, tY: T ? y(T.v).toFixed(1) : 0, tLabel: T ? 'Target ' + fmtTarget(k, T.v) : '',
    paceFrom: T ? monthName(T.from) : '', moves: mv, hasMoves: mv.length > 0,
    yMax: y(smx).toFixed(0), yMin: y(smn).toFixed(0), maxLab: fmt(k, smx), minLab: fmt(k, smn), xEndLab: monthName(SPAN, true), xStartLab: monthName(1, true),
    alt: N.name + ' by ' + (N.quarterly ? 'quarter' : 'month') + ', ' + monthName(months[0]) + ' to ' + monthName(last[0]) + ', from ' + fmt(k, pts[0][1]) + ' to ' + fmt(k, last[1]) + (T ? ', against a target of ' + fmtTarget(k, T.v) + ' by ' + monthName(T.by) : '') };
}

// ---------- Node and driver display at a step ----------
export function nodeValue(k, S) { const L = lastMonth(k, S.through); return NODES[k].notMeasured ? 'No data yet' : !L ? '—' : fmt(k, val(k, L)); }
export function nodeValueUnit(k, S) { const N = NODES[k], v = nodeValue(k, S), u = unitText(k); return N.notMeasured || !u ? v : v + ' ' + u; }
export function goalContext(S) { const L = S.through; if (!L) return ''; const g = (val(GOAL, L) / val(GOAL, L - 12) - 1) * 100; return '+' + Math.round(g) + '% in a year'; }
export function stepTitle(st) {
  if (st.kind === 'data') {
    const S = stateAt(st.i), n = Object.keys(S.nodes).reduce((a, k) => a + movesOf(k, S).list.filter((mv) => mv.month > RUNS[st.run - 2].through).length, 0);
    return monthOnly(RUNS[st.run - 1].through) + ' data lands' + (n ? ': ' + n + ' unusual ' + (n === 1 ? 'move' : 'moves') : '');
  }
  return decisionTitle(st.date);
}
export function asOfGroups(si, pick) {
  return RUNS.slice().reverse().map((r) => ({
    label: 'Run ' + r.id + ' · Data through ' + monthName(r.through),
    items: STEPS.filter((s) => s.run === r.id).slice().reverse().map((s) => ({ i: s.i, date: s.label, title: stepTitle(s), on: s.i === si, isData: s.kind === 'data', isReview: s.review,
      bg: s.i === si ? '#EEF0F3' : 'transparent', fw: s.i === si ? 600 : 400, pick: () => pick(s.i) }))
  }));
}

export const KIND_WORD = [['driver', 'drivers'], ['target', 'targets'], ['accept', 'research'], ['init', 'initiatives'], ['close', 'initiatives'], ['answer', 'answers'], ['rank', 'the learning agenda']];
export function decisionTitle(date) {
  const ps = PROPOSALS.filter((p) => p.status === 'approved' && p.decided === date);
  if (ps.length <= 2) return ps.map((p) => p.title).join('; ');
  const kinds = [];
  KIND_WORD.forEach(([k, w]) => { if (kinds.indexOf(w) < 0 && ps.some((p) => p.changes.some((c) => c.k === k))) kinds.push(w); });
  return (ps.some((p) => p.decider === 'Leadership') ? 'Leadership and owners approve ' : 'Owners approve ') + andList(kinds.slice(0, 3));
}
