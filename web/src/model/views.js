// View models shared by the views: the tree canvas, the phone outline, the details panel, the pages, and the lists.
// Ported from the approved v6 mockups.
import {
  AGAINST, CHANGE_TYPE, DATA_STEP_FROM_RUN, DATA_STYLE, DEF_LINKS, DRIVERS, FORMULAS, GOAL,
  INITIATIVES, KIND_WORD, LAST, LEVELS, MECH, MONTHS, MOVE_STYLE, NODES,
  NODE_ORDER, PACE_STYLE, PACE_WORD, PROPOSALS, QUESTIONS, RAMP, RESEARCH, RHOW,
  RUNS, RWORD, SPAN, STATE_CACHE, STEPS, TARGETS, WORD, addUp,
  andList, asOfGroups, authorText, chainAt, changeText, chartGeom, chip, current,
  decisionTitle, defLinks, delivered, dlong, dots, driverName, dshow, fixDelivered,
  fmt, fmtChange, fmtGap, fmtTarget, fmtWithUnit, goalContext, heldText, historyFor,
  initTouches, initView, initsFor, lastMonth, level, levelColor, lname, median,
  monthName, monthOnly, moveBadge, moveExplanation, moveSentence, moveState, moveStyle, moveTip,
  movesOf, nextRun, nodeOf, nodeValue, nodeValueUnit, onChain, openRank, paceOf,
  paceText, paceView, pathsToGoal, pendingChanges, questionView, questionsAt, queueAt, reconcile,
  researchChip, researchFor, restsOn, runAt, rungOf, stateAt, stepTitle, strongest,
  testOf, touches, val, weakScore, ymShow
} from './model.js';

// Shared view models: the tree canvas, the phone outline, the details panel, and the as-of picker.
// The desktop tree's layout is hand-placed for the demo tree, as the mockups drew it. The agent's trees need an
// automatic layout (milestone 6).
export const LAYOUT = { n1: [330, 32], n2: [40, 136], n3: [348, 136], n4: [656, 136], n11: [40, 240], n10: [256, 240], n5: [656, 240], n8: [420, 344], n6: [656, 344], n9: [420, 448], n7: [656, 448] };
export const ROUTES = {
  l2_1: { pts: [[96, 136], [96, 112], [400, 112], [400, 88]] },
  l3_1: { pts: [[440, 136], [440, 88]] },
  l4_1: { pts: [[748, 136], [748, 112], [480, 112], [480, 88]] },
  l5_4: { pts: [[748, 240], [748, 192]] },
  '11→2': { pts: [[132, 240], [132, 192]], pill: [132, 216] },
  '10→3': { pts: [[380, 240], [380, 192]], pill: [380, 216] },
  '8→3': { pts: [[470, 344], [470, 192]], pill: [470, 320] },
  '6→5': { pts: [[748, 344], [748, 296]], pill: [748, 320] },
  '7→6': { pts: [[748, 448], [748, 400]], pill: [748, 424] },
  '8→6': { pts: [[604, 372], [656, 372]], pill: [630, 372] },
  '9→8': { pts: [[448, 448], [448, 400]], pill: [448, 424] },
  '8→5': { pts: [[580, 344], [580, 268], [656, 268]], pill: [580, 320] }
};
export const SELRING = '0 0 0 2px #FFFFFF, 0 0 0 4px #2457D6';
export const NONE_CHIP = { label: '', fg: '#16181D', bg: '#FFFFFF', bd: '#FFFFFF', dots: [], hasDots: false };
export const PENDING_CHIP = { label: 'Proposed', fg: '#4A5058', bg: '#FFFFFF', bd: '#9AA0A8', dots: [], hasDots: false };

export function pendingDriver(d, S) { return pendingChanges(S, (c) => c.k === 'driver' && c.d === d)[0] || null; }
export function pendingTarget(k, S) { return pendingChanges(S, (c) => c.k === 'target' && c.n === k)[0] || null; }
export function pendingResearch(d, S) { return pendingChanges(S, (c) => c.k === 'accept' && (RESEARCH[c.r].tests || []).some((t) => t.d === d)).map((x) => x.c.r); }
export function driverShown(d, S) { return !!S.drivers[d] || !!pendingDriver(d, S); }
export function ord(n) { const s = ['th', 'st', 'nd', 'rd'], v = n % 100; return s[(v - 20) % 10] || s[v] || s[0]; }

// ---------- Tree canvas (desktop) ----------
export function arrowHead(a, b, w) {
  const dx = Math.sign(b[0] - a[0]), dy = Math.sign(b[1] - a[1]), L = 5 + w * 1.6, H = 2.5 + w * 1.1;
  const bx = b[0] - dx * L, by = b[1] - dy * L;
  return { tip: 'M' + b[0] + ' ' + b[1] + ' L' + (bx - dy * H) + ' ' + (by + dx * H) + ' L' + (bx + dy * H) + ' ' + (by - dx * H) + ' Z', end: [b[0] - dx * (L - 1), b[1] - dy * (L - 1)] };
}
export function linkPath(pts, w) {
  const n = pts.length, h = arrowHead(pts[n - 2], pts[n - 1], w), p = pts.slice(0, n - 1).concat([h.end]);
  return { d: p.map((q, i) => (i ? 'L' : 'M') + q[0] + ' ' + q[1]).join(' '), head: h.tip };
}
// Focus: the searched metric(s) plus everything upstream that drives them, through formulas and drivers.
export function focusSet(q, S) {
  const t = (q || '').trim().toLowerCase().replace(/^#/, '');
  if (!t) return null;
  const hits = NODE_ORDER.filter((k) => S.nodes[k] && (NODES[k].num === t || NODES[k].name.toLowerCase().indexOf(t) >= 0));
  const edges = DEF_LINKS.filter((l) => S.formulas[l.to]).map((l) => ({ id: l.id, from: l.from, to: l.to }))
    .concat(Object.keys(DRIVERS).filter((d) => driverShown(d, S)).map((d) => ({ id: d, from: DRIVERS[d].from, to: DRIVERS[d].to })));
  const nodes = {}, links = {}, stack = hits.slice();
  hits.forEach((k) => { nodes[k] = true; });
  while (stack.length) { const k = stack.pop(); edges.forEach((e) => { if (e.to === k) { links[e.id] = true; if (!nodes[e.from]) { nodes[e.from] = true; stack.push(e.from); } } }); }
  return { hits: hits, nodes: nodes, links: links, up: Object.keys(nodes).length - hits.length };
}
export function focusVals(q, F, set, clear) {
  const on = !!(q && q.trim());
  let note = '', fg = '#5B616B';
  if (on && !F.hits.length) { note = 'No metric matches.'; fg = '#B4400B'; }
  else if (on) {
    const who = F.hits.length === 1 ? NODES[F.hits[0]].num + ' ' + NODES[F.hits[0]].name : F.hits.length + ' metrics';
    note = F.up ? who + ' and the ' + F.up + ' ' + (F.up === 1 ? 'metric' : 'metrics') + ' that drive ' + (F.hits.length === 1 ? 'it' : 'them') : who + '. Nothing drives ' + (F.hits.length === 1 ? 'it' : 'them') + ' yet.';
  }
  return { q: q || '', on: on, note: note, noteFg: fg, bd: on && F.hits.length ? '#2457D6' : '#D5D8DE', onQ: (e) => set(e.target.value), clear: clear };
}
export function treeCanvas(S, sel, h, F) {
  const C = onChain(S), isSel = (t, id) => !!sel && sel.t === t && sel.id === id;
  const DIM = 0.16, opL = (id) => (!F || F.links[id] ? 1 : DIM), opN = (k) => (!F || F.nodes[k] ? 1 : DIM);
  const links = [], pills = [];
  DEF_LINKS.forEach((l) => {
    if (!S.formulas[l.to]) return;
    const w = C.links[l.id] ? 4 : 2, p = linkPath(ROUTES[l.id].pts, w);
    links.push({ id: l.id, d: p.d, head: p.head, c: C.links[l.id] ? '#16181D' : MECH, w: w, dash: 'none', op: opL(l.id) });
  });
  Object.keys(DRIVERS).forEach((d) => {
    if (!driverShown(d, S)) return;
    const R = ROUTES[d], lv = level(d, S), pend = !S.drivers[d], p = linkPath(R.pts, 2);
    links.push({ id: d, d: p.d, head: p.head, c: pend ? '#9AA0A8' : levelColor(lv), w: 2, dash: pend ? '4 4' : (lv.key === 'untested' ? '6 5' : 'none'), op: opL(d) });
    const ds = pend ? [] : dots(lv.key === 'untested' ? { rung: 0, dir: 'none' } : lv);
    const wd = pend ? 66 : 40;
    pills.push({ id: d, left: R.pill[0] - wd / 2, top: R.pill[1] - 10, w: wd, pend: pend, dotted: !pend, dots: ds,
      bd: pend ? '#9AA0A8' : (lv.key === 'untested' ? '#D5D8DE' : lv.dir === 'against' ? '#F2C4AE' : '#C5D4F5'), bs: pend ? 'dashed' : 'solid',
      label: 'Driver ' + driverName(d) + ': ' + (pend ? 'proposed' : WORD[lv.key]), ring: isSel('e', d) ? '0 0 0 2px #2457D6' : 'none',
      pick: () => h.select({ t: 'e', id: d }), hover: () => h.hover({ t: 'e', id: d }), op: opL(d) });
  });
  const nodes = NODE_ORDER.filter((k) => S.nodes[k]).map((k) => {
    const N = NODES[k], P = LAYOUT[k], pv = paceView(k, S), mb = moveBadge(k, S), chain = !!C.nodes[k], goal = !!N.goal, nm = !!N.notMeasured;
    return { id: k, left: P[0], top: P[1], w: goal ? 220 : 184, num: N.num, name: N.name, value: nodeValue(k, S), ctx: goal ? goalContext(S) : '', hasCtx: goal,
      pace: pv, hasPace: pv.has, paceLabel: pv.has ? pv.word + ', ' + pv.text : '', move: mb, hasMove: mb.has,
      bg: goal ? '#16181D' : nm ? '#F2F3F5' : '#FFFFFF', fg: goal ? '#FFFFFF' : '#16181D', sub: goal ? '#C9CDD4' : '#5B616B',
      nbBg: goal ? '#3A3F48' : '#EEF0F3', nbFg: goal ? '#FFFFFF' : '#2B3038',
      bd: goal ? '#16181D' : chain ? '#16181D' : nm ? '#9AA0A8' : '#D5D8DE', bw: chain && !goal ? 2 : 1, bs: nm ? 'dashed' : 'solid',
      ring: isSel('n', k) ? SELRING : '0 1px 2px rgba(22,24,29,.06)',
      pick: () => h.select({ t: 'n', id: k }), hover: () => h.hover(k), op: opN(k) };
  });
  const ch = C.chain;
  return { links: links, pills: pills, nodes: nodes, hasGap: !!ch, gapNode: ch ? NODES[ch.first].num : '', gapText: ch ? ch.text.replace(/^Biggest gap: /, '') : '',
    gapPick: () => ch && h.select({ t: 'n', id: ch.first }), gapOp: F && ch ? DIM : 1 };
}
export const LEVEL_DEF = { experiment: 'Strong: backed by a randomized experiment.', 'quasi-experiment': 'Moderate: backed by a natural experiment.',
  adjusted: 'Promising: holds after controlling for other factors.', observed: 'Rationale: correlation or interviews only.',
  untested: 'Untested: no research yet, so the line is dashed.', against: 'Not supported: the best research argues against it.' };
export function driverTip(d, S) {
  const D = DRIVERS[d], R = ROUTES[d], lv = level(d, S), pend = !S.drivers[d], x = R.pill[0], y = R.pill[1];
  const notes = pend ? [{ t: 'Proposed: not accepted into the tree yet, so it’s grey and dashed.' }]
    : [{ t: LEVEL_DEF[lv.key] }].concat(lv.key === 'untested' ? [] : [{ t: 'Dots show the strongest evidence, from 1 (correlation) to 4 (randomized experiment). ' + lv.n + (lv.n === 1 ? ' study' : ' studies') + '.' }]);
  return { on: true, left: Math.max(16, Math.min(880 - 304, x - 144)), top: y <= 400 ? (y + 18) + 'px' : 'auto', bottom: y > 400 ? (744 - y + 18) + 'px' : 'auto',
    name: 'Driver ' + driverName(d) + ' · ' + (pend ? 'Proposed' : WORD[lv.key]), biz: D.stmt, hasM: false, metric: '', hasT: false, target: '', hasMv: false, mv: '', notes: notes };
}
export function tipVals(k, S) {
  if (!k) return { on: false };
  if (typeof k === 'object') return driverTip(k.id, S);
  const N = NODES[k], P = LAYOUT[k], pv = paceView(k, S), mb = moveBadge(k, S), C = onChain(S), notes = [];
  if (C.nodes[k] && !N.goal) notes.push({ t: 'Bold outline: on the path that explains most of the gap to the ARR target.' });
  if (S.formulas[k]) notes.push({ t: 'Solid black lines in: they add up by definition, through its formula.' });
  return { on: true, left: Math.max(16, Math.min(880 - 304, P[0])), top: P[1] <= 240 ? (P[1] + 66) + 'px' : 'auto', bottom: P[1] > 240 ? (744 - P[1] + 10) + 'px' : 'auto',
    name: N.num + ' ' + N.name, biz: N.biz, hasM: !!N.notMeasured, metric: N.notMeasured ? 'No data yet, so the box is dashed. Needs ' + N.needs + '.' : '',
    hasT: pv.has, target: pv.has ? pv.word + ' (' + pv.g + '): ' + pv.text.charAt(0).toLowerCase() + pv.text.slice(1) + '. Target ' + pv.target.charAt(0).toLowerCase() + pv.target.slice(1) + '.' : '',
    hasMv: mb.has, mv: mb.has ? mb.word + ': ' + moveSentence(mb.mv) : '', notes: notes };
}

// ---------- Phone outline ----------
export function outlineRows(S, sel, h, F) {
  const C = onChain(S), seen = {}, rows = [], isSel = (t, id) => !!sel && sel.t === t && sel.id === id;
  const kids = (p) => {
    const out = [];
    if (S.formulas[p]) FORMULAS[p].terms.forEach((t) => out.push({ n: t.n, link: 'l' + NODES[t.n].num + '_' + NODES[p].num, def: true, pend: false }));
    Object.keys(DRIVERS).forEach((d) => { if (DRIVERS[d].to === p && driverShown(d, S)) out.push({ n: DRIVERS[d].from, link: d, def: false, pend: !S.drivers[d] }); });
    const key = (x) => [C.nodes[x.n] ? 0 : 1, x.pend ? 1 : 0, C.drivers[x.link] ? 0 : 1, parseInt(NODES[x.n].num, 10)];
    out.sort((a, b) => { const x = key(a), y = key(b); for (let i = 0; i < 4; i++) if (x[i] !== y[i]) return x[i] - y[i]; return 0; });
    return out;
  };
  const walk = (n, depth, via) => {
    const again = !!seen[n]; seen[n] = true;
    rows.push({ n: n, depth: depth, via: via, again: again });
    if (!again) kids(n).forEach((k) => walk(k.n, depth + 1, k));
  };
  // With a focus search, each matching metric roots its own outline of what drives it.
  if (F) F.hits.forEach((k) => { if (!seen[k]) walk(k, 0, null); });
  else if (S.nodes[GOAL]) walk(GOAL, 0, null);
  return rows.map((r) => {
    const N = NODES[r.n], pv = paceView(r.n, S), mb = moveBadge(r.n, S), chain = !!C.nodes[r.n] && (!r.via || r.via.def), via = r.via;
    let c = NONE_CHIP, hasChip = false, chipLabel = '';
    if (via && !via.def) { hasChip = true; c = via.pend ? PENDING_CHIP : chip(level(via.link, S)); chipLabel = 'Driver ' + driverName(via.link) + ', ' + c.label; }
    const on = isSel('n', r.n) || (via && !via.def && isSel('e', via.link));
    return { num: N.num, name: N.name, value: nodeValue(r.n, S), ctx: N.goal ? goalContext(S) : '', hasCtx: !!N.goal, pace: pv, hasPace: pv.has, paceLabel: pv.has ? pv.word + ', ' + pv.text : '',
      move: mb, hasMove: mb.has, c: c, hasChip: hasChip, chipLabel: chipLabel, pad: 12 + r.depth * 14, rule: chain ? '#16181D' : 'transparent', fw: chain ? 700 : 600,
      bg: on ? '#EEF3FD' : 'transparent', nbBg: N.goal ? '#16181D' : '#EEF0F3', nbFg: N.goal ? '#FFFFFF' : '#2B3038', isGoal: !!N.goal,
      pick: () => h.select({ t: 'n', id: r.n }), pickE: () => h.select(via && !via.def ? { t: 'e', id: via.link } : { t: 'n', id: r.n }) };
  });
}

// ---------- As of ----------
export function asOfVals(si, pick) {
  return RUNS.slice().reverse().map((r) => ({
    label: 'Run ' + r.id + ' · Data through ' + monthName(r.through),
    items: STEPS.filter((s) => s.run === r.id).slice().reverse().map((s) => ({ date: s.label, title: stepTitle(s), on: s.i === si,
      isData: s.kind === 'data', isReview: s.review, bg: s.i === si ? '#EEF0F3' : 'transparent', fw: s.i === si ? 600 : 400, pick: () => pick(s.i) }))
  }));
}

// ---------- Details panel ----------
export function nextTab(t, sel) {
  if (!sel) return 'ev';
  if (sel.t === 'n') return ['ev', 'target', 'inits', 'def', 'qs', 'hist'].indexOf(t) >= 0 ? t : 'ev';
  return ['ev', 'rests', 'qs', 'hist'].indexOf(t) >= 0 ? t : 'ev';
}
export function chartVals(k, S, H) {
  const N = NODES[k];
  if (N.notMeasured) return { measured: false, notMeasured: true, needs: N.needs || '' };
  const g = chartGeom(k, S, H, 8);
  if (!g.measured) return { measured: false, notMeasured: false };
  const T = S.targets[k], last = val(k, lastMonth(k, S.through));
  const below = T ? last > T.v : false;
  return Object.assign(g, { notMeasured: false, H: H, yMaxLab: g.yMax - 6, yMinLab: g.yMin - 6,
    tLabTop: T ? (below ? Number(g.tY) + 6 : Number(g.tY) - 20) : 0,
    caption: T ? 'Even pace from ' + monthName(T.from) + ' to the target.' : '', hasCaption: !!T,
    tooLittle: movesOf(k, S).tooLittle,
    marks: g.moves.map((m) => ({ xp: m.xp, y: m.yv, label: (m.mv.up ? 'Unusual jump in ' : 'Unusual drop in ') + monthName(m.m) })) });
}
export const MOVE_WORD = { open: '', proposed: 'Proposed', data: 'Data issue', fixed: 'Fixed', cleared: 'Business change' };
export function movesVals(k, S, h) {
  return movesOf(k, S).list.map((mv) => {
    const st = moveState(mv, S), ex = moveExplanation(k, mv.month, S), r = ex.r || ex.pending;
    const R = r ? RESEARCH[r] : null;
    const sy = moveStyle(st);
    return { word: st === 'open' ? (mv.up ? 'Unusual jump' : 'Unusual drop') : MOVE_WORD[st], fg: sy.fg, bg: sy.bg, bd: sy.bd, sentence: moveSentence(mv),
      hasFinding: !!R, pending: !ex.r && !!ex.pending, finding: R ? R.describes.finding : '', rid: r || '', by: R ? authorText(r) + ', ' + dshow(R.date) : '',
      tag: ex.r ? 'Fact finding' : 'Fact finding, proposed' };
  });
}
export function researchRow(r, d, S, h) {
  const R = RESEARCH[r], t = testOf(r, d), held = (R.held || []).map((x) => (NODES[x] ? { label: NODES[x].num + ' ' + lname(x), isNode: true, notNode: false, go: () => h.select({ t: 'n', id: x }) } : { label: x, isNode: false, notNode: true, go: () => {} }));
  return { id: r, c: researchChip(r, d), finding: t.finding, effect: t.effect, hasCaveat: !!R.caveat, caveat: R.caveat || '', method: R.method, how: R.how, sample: R.sample,
    held: held, hasHeld: held.length > 0, by: authorText(r) + ', ' + dshow(R.date), link: R.by === 'agent' ? r + ' query and output' : R.doc || 'Document',
    pending: !S.accepted[r], replaces: R.replaces ? 'Rerun of ' + R.replaces + ' with the full year.' : '', hasReplaces: !!R.replaces };
}
export function driverRows(list, S, h) {
  return list.map((x) => {
    if (x.def) return { name: NODES[x.from].num + '→' + NODES[x.to].num, other: NODES[x.other].num + ' ' + NODES[x.other].name, c: chip({ key: 'definition' }), line: '', hasLine: false, go: () => h.select({ t: 'n', id: x.other }) };
    const d = x.d, pend = !S.drivers[d], s = pend ? null : strongest(d, S);
    const c = pend ? PENDING_CHIP : chip(level(d, S));
    const line = pend ? DRIVERS[d].stmt : s ? testOf(s, d).finding : 'No research yet.';
    return { name: driverName(d), other: NODES[x.other].num + ' ' + NODES[x.other].name, c: c, line: line, hasLine: true, go: () => h.select({ t: 'e', id: d }) };
  });
}
export function initCard(i, S, pend) {
  const v = initView(i, S);
  return Object.assign(v, { pend: !!pend, stateLine: v.owner + ' · ' + v.due, hasDone: v.done && !pend });
}
export function groupInits(ids, S, pendIds) {
  const kinds = [['business', 'Business'], ['data', 'Data'], ['research', 'Research']];
  return kinds.map((k) => ({ label: k[1], items: ids.filter((i) => INITIATIVES[i].kind === k[0]).map((i) => initCard(i, S, pendIds.indexOf(i) >= 0)) })).filter((g) => g.items.length);
}
export function nodeInitIds(k, S) {
  const touch = (i) => { const I = INITIATIVES[i]; if ((I.moves || []).concat(I.measures || [], I.fixes || []).indexOf(k) >= 0) return true; return (I.answers || []).some((x) => DRIVERS[x] && (DRIVERS[x].from === k || DRIVERS[x].to === k)); };
  const ids = Object.keys(S.inits).filter(touch), pend = pendingChanges(S, (c) => c.k === 'init' && touch(c.i)).map((x) => x.c.i);
  return { ids: ids.concat(pend), pend: pend };
}
export function questionRows(S, filter, h) {
  const Q = questionsAt(S, filter);
  return Q.all.map((x) => ({ q: x.q, text: x.text, state: x.stateWord, sfg: x.state === 'answered' ? '#4A5058' : '#16181D', sbg: x.state === 'answered' ? '#F2F3F5' : x.state === 'partly' ? '#E9EBEE' : '#FFFFFF',
    sbd: x.state === 'open' ? '#9AA0A8' : 'transparent', tfg: x.state === 'answered' ? '#4A5058' : '#16181D', asked: x.askedBy + ', ' + x.asked,
    hasAnswer: !!x.answer, answer: x.answer, strength: x.strength, flags: x.flags.map((f) => ({ f: f })), hasFlags: x.flags.length > 0, chain: x.chain && x.state !== 'answered', rank: x.rank ? 'Rank ' + x.rank : '', hasRank: !!x.rank }));
}
export function historyRows(id, S, h) {
  return historyFor(id, S).map((r) => {
    const st = STEPS.find((s) => s.date === r.date);
    return { date: r.dateText, type: r.type, ref: r.ref, hasRef: !!r.ref && r.type !== 'Question' && r.type !== 'Research', text: r.text, who: r.who, fc: r.proposed ? '#5B616B' : '#16181D',
      jump: () => st && h.asOf(st.i) };
  });
}
export function restsOnDriver(d, S) {
  const tg = [], it = [];
  Object.keys(S.targets).forEach((k) => { const r = restsOn(k, S); if (r && r.drivers.indexOf(d) >= 0) tg.push({ k: k, r: r }); });
  Object.keys(S.inits).forEach((i) => { const I = INITIATIVES[i]; if (I.kind !== 'business') return; const r = restsOn(I.moves[0], S); if (r && r.drivers.indexOf(d) >= 0) it.push({ i: i, r: r }); });
  return { targets: tg, inits: it };
}
export function panelVals(sel, tab, S, h, H) {
  const isN = !!sel && sel.t === 'n', isE = !!sel && sel.t === 'e';
  let nd = {}, lk = {}, ch = { measured: false, notMeasured: false };
  if (isN) {
    const k = sel.id, N = NODES[k], pv = paceView(k, S), T = S.targets[k], pT = pendingTarget(k, S);
    ch = chartVals(k, S, H || 80);
    const ins = [], outs = [];
    Object.keys(DRIVERS).forEach((d) => { if (!driverShown(d, S)) return; if (DRIVERS[d].to === k) ins.push({ d: d, other: DRIVERS[d].from }); if (DRIVERS[d].from === k) outs.push({ d: d, other: DRIVERS[d].to }); });
    DEF_LINKS.forEach((l) => { if (l.from === k && S.formulas[l.to]) outs.unshift({ def: true, from: k, to: l.to, other: l.to }); });
    const rec = S.formulas[k] ? reconcile(k, S) : null, au = addUp(k, S), ro = T ? restsOn(k, S) : null;
    const ii = nodeInitIds(k, S);
    nd = { num: N.num, name: N.name, value: nodeValueUnit(k, S), isGoal: !!N.goal, ctx: N.goal ? goalContext(S) : '', hasCtx: !!N.goal,
      pace: pv, hasPace: pv.has, statusTarget: pv.has ? 'Target ' + pv.target.charAt(0).toLowerCase() + pv.target.slice(1) : '',
      moves: movesVals(k, S, h), hasMoves: movesOf(k, S).list.length > 0,
      hasFormula: !!S.formulas[k], formula: S.formulas[k] ? FORMULAS[k].text : '',
      terms: S.formulas[k] ? FORMULAS[k].terms.map((t) => ({ label: NODES[t.n].num + ' ' + NODES[t.n].name, go: () => h.select({ t: 'n', id: t.n }) })) : [],
      rec: rec ? rec.text : '', recFg: rec && !rec.ok ? '#A33608' : '#2B3038',
      ins: driverRows(ins, S, h), outs: driverRows(outs, S, h), hasIns: ins.length > 0, hasOuts: outs.length > 0, noLinks: !ins.length && !outs.length && !S.formulas[k],
      t: { has: !!T, pending: !T && !!pT, pendText: pT ? (NODES[k].better === 'down' ? 'At most ' : '') + fmtTarget(k, pT.c.t.v) + ' by ' + monthName(pT.c.t.by) + ', waiting on ' + pT.p.decider + '.' : '',
        word: pv.has ? pv.word : '', g: pv.g, fg: pv.fg, bg: pv.bg, bd: pv.bd, gap: pv.has ? pv.text : '',
        target: pv.has ? pv.target : '', from: T ? monthName(T.from) + ', ' + fmt(k, val(k, T.from)) : '',
        agreed: T ? (T.decider === 'Leadership' ? 'Leadership review' : T.decider) + ', ' + dshow(T.decided) : '',
        hasRests: !!ro && ro.drivers.length > 0, rests: ro ? ro.text : '', restsFg: ro && ro.against ? '#A33608' : '#2B3038', restsFw: ro && ro.against ? 600 : 400,
        hasAddUp: !!au, addUp: au ? au.text : '', addFg: au && !au.ok ? '#A33608' : '#2B3038',
        docs: T ? T.docs.map((x) => ({ title: x[0], by: x[1] })) : [] },
      noT: !T && !pT,
      initGroups: groupInits(ii.ids, S, ii.pend), hasInits: ii.ids.length > 0, noInits: ii.ids.length === 0,
      biz: N.biz, owner: N.owner, grain: N.grain, yaml: N.yaml, tables: N.tables, model: N.model, measured: !N.notMeasured, notMeasured: !!N.notMeasured, needs: N.needs || '' };
  }
  if (isE) {
    const d = sel.id, D = DRIVERS[d], lv = level(d, S), pend = !S.drivers[d], P = pend ? pendingDriver(d, S) : null;
    const cur = researchFor(d, S), pr = pendingResearch(d, S);
    const rows = cur.map((r) => researchRow(r, d, S, h)).concat(pr.map((r) => researchRow(r, d, S, h)));
    const rung = lv ? lv.rung : 0, against = !!lv && lv.dir === 'against';
    const ladder = [1, 2, 3, 4].map((i) => ({ label: RWORD[i], bg: i <= rung ? (against ? AGAINST : RAMP[i]) : '#E9EBEE', fg: i === rung ? '#16181D' : '#5B616B', fw: i === rung ? 600 : 400 }));
    const n = cur.length;
    let levelText = pend ? 'Proposed, not in the tree yet' : 'Untested';
    if (lv && lv.key !== 'untested') levelText = against ? 'Not supported: ' + RWORD[rung].toLowerCase() + ' research against it' : RWORD[rung] + ', from ' + n + ' research ' + (n === 1 ? 'record' : 'records');
    const planned = Object.keys(S.inits).filter((i) => INITIATIVES[i].kind === 'research' && !delivered(i, S) && INITIATIVES[i].answers.indexOf(d) >= 0)
      .map((i) => ({ who: INITIATIVES[i].owner, what: INITIATIVES[i].name, when: INITIATIVES[i].due ? 'Due ' + ymShow(INITIATIVES[i].due) : '' }));
    const q = queueAt(S), qi = q.findIndex((x) => x.kind === 'driver' && x.id === d), nr = nextRun(S);
    if (qi >= 0) planned.push({ who: 'The agent', what: 'Up next for run ' + nr, when: (qi + 1) + ord(qi + 1) + ' of ' + q.length + ' in the queue' });
    const ro = restsOnDriver(d, S);
    lk = { name: driverName(d), fromNum: NODES[D.from].num, fromName: NODES[D.from].name, toNum: NODES[D.to].num, toName: NODES[D.to].name,
      goFrom: () => h.select({ t: 'n', id: D.from }), goTo: () => h.select({ t: 'n', id: D.to }),
      c: pend ? PENDING_CHIP : chip(lv), stmt: D.stmt, levelText: levelText, levelFg: against ? '#A33608' : '#16181D', ladder: ladder, hasLadder: !pend,
      research: rows, n: rows.length, noResearch: rows.length === 0, planned: planned, hasPlanned: planned.length > 0,
      hasProposal: !!P, proposal: P ? P.p.title + '. ' + P.p.summary : '', proposalBy: P ? 'Waiting on ' + P.p.decider : '',
      rTargets: ro.targets.map((x) => ({ label: NODES[x.k].num + ' ' + NODES[x.k].name, text: (NODES[x.k].better === 'down' ? 'At most ' : '') + fmtTarget(x.k, S.targets[x.k].v) + ' by ' + monthName(S.targets[x.k].by), warn: x.r.weakest === d && x.r.against, go: () => h.select({ t: 'n', id: x.k }) })),
      rInits: ro.inits.map((x) => ({ label: INITIATIVES[x.i].name, text: INITIATIVES[x.i].owner, warn: x.r.weakest === d && x.r.against })),
      hasRT: ro.targets.length > 0, hasRI: ro.inits.length > 0, noRests: !ro.targets.length && !ro.inits.length };
    lk.rTargets.forEach((x) => { x.fg = x.warn ? '#A33608' : '#16181D'; x.note = x.warn ? 'Rests on a driver that is not supported' : ''; });
    lk.rInits.forEach((x) => { x.fg = x.warn ? '#A33608' : '#16181D'; x.note = x.warn ? 'Rests on a driver that is not supported' : ''; });
  }
  const id = sel ? sel.id : null;
  const qfilter = isN ? (x) => x === id || (DRIVERS[x] && (DRIVERS[x].from === id || DRIVERS[x].to === id)) : (x) => x === id;
  const qs = sel ? questionRows(S, qfilter, h) : [];
  const log = sel ? historyRows(id, S, h) : [];
  const TABS = isN ? [['ev', 'Drivers'], ['target', 'Target'], ['inits', 'Initiatives'], ['def', 'Definition'], ['qs', 'Questions'], ['hist', 'History']]
    : [['ev', 'Evidence'], ['rests', 'Rests on it'], ['qs', 'Questions'], ['hist', 'History']];
  const tabs = TABS.map((x) => ({ label: x[1], on: tab === x[0], fg: tab === x[0] ? '#16181D' : '#5B616B', bd: tab === x[0] ? '#16181D' : 'transparent', fw: tab === x[0] ? 600 : 500, go: () => h.setTab(x[0]) }));
  return { ch: ch, nd: nd, lk: lk, qsList: qs, noQs: qs.length === 0, log: log, noLog: log.length === 0, tabs: tabs, tabJust: isN ? 'space-between' : 'flex-start', tabGap: isN ? '8px' : '22px',
    selIsNode: isN, selIsLink: isE, hasSel: !!sel,
    showNodeEv: tab === 'ev' && isN, showLinkEv: tab === 'ev' && isE, showTarget: tab === 'target' && isN, showInits: tab === 'inits' && isN, showDef: tab === 'def' && isN,
    showRests: tab === 'rests' && isE, showQs: tab === 'qs' && !!sel, showHist: tab === 'hist' && !!sel };
}
// ---------- Metric view: one card per metric ----------
export function stopThen(fn) { return (e) => { if (e && e.stopPropagation) e.stopPropagation(); fn(); }; }
export function waitsOn(k, S) {
  const id = Object.keys(S.inits).find((i) => (INITIATIVES[i].measures || []).indexOf(k) >= 0 && !delivered(i, S));
  return id ? { name: INITIATIVES[id].name, due: INITIATIVES[id].due ? 'due ' + ymShow(INITIATIVES[id].due) : 'no due date' } : null;
}
export function metricCards(S, sel, h, q, hideNoData, hov) {
  const t = (q || '').trim().toLowerCase().replace(/^#/, '');
  const isSel = (tt, id) => !!sel && sel.t === tt && sel.id === id;
  return NODE_ORDER.filter((k) => S.nodes[k]).filter((k) => {
    const N = NODES[k];
    if (hideNoData && N.notMeasured) return false;
    return !t || N.num === t || N.name.toLowerCase().indexOf(t) >= 0;
  }).map((k) => {
    const N = NODES[k], pv = paceView(k, S), mb = moveBadge(k, S), ch = chartVals(k, S, 80), w = N.notMeasured ? waitsOn(k, S) : null;
    const links = Object.keys(DRIVERS).filter((d) => DRIVERS[d].to === k && driverShown(d, S)).map((d) => {
      const pend = !S.drivers[d], c = pend ? PENDING_CHIP : chip(level(d, S));
      return { name: driverName(d), c: c, noDots: !c.hasDots, label: 'Driver ' + driverName(d) + ', ' + c.label, on: isSel('e', d) ? '#2457D6' : '#E3E5E9', go: stopThen(() => h.select({ t: 'e', id: d })) };
    });
    const terms = S.formulas[k] ? FORMULAS[k].text : '';
    return { id: k, num: N.num, name: N.name, biz: N.biz, value: nodeValue(k, S), unit: N.notMeasured ? '' : (N.unit || ''), ctx: N.goal ? goalContext(S) : '', hasCtx: !!N.goal,
      pace: pv, hasPace: pv.has, paceLabel: pv.has ? pv.word + ', ' + pv.text : '', paceShort: pv.has ? pv.word + ' ' + pv.short : '', paceTarget: pv.has ? 'Target ' + pv.target.charAt(0).toLowerCase() + pv.target.slice(1) : '', tooLittle: !!ch.tooLittle,
      move: mb, hasMove: mb.has, ch: ch, measured: !!ch.measured, notMeasured: !!N.notMeasured, needs: N.needs || '',
      hasWait: !!w, noWait: !w, waitName: w ? w.name : '', waitDue: w ? w.due : '', goWait: stopThen(() => h.selectTab({ t: 'n', id: k }, 'inits')),
      isGoal: !!N.goal, hasFormula: !!terms, formula: terms, links: links, hasLinks: links.length > 0,
      bd: isSel('n', k) ? '#2457D6' : '#E3E5E9', ring: isSel('n', k) ? '0 0 0 1px #2457D6' : '0 1px 2px rgba(22,24,29,.04)',
      tipOn: hov === k, hover: () => h.hover(k), mvTipOn: hov === 'mv:' + k, mvHover: () => h.hover('mv:' + k), mvTip: mb.has ? mb.tip : [],
      pick: () => h.select({ t: 'n', id: k }) };
  });
}
// ---------- Metric page: the panel's node view laid out as one page, with research under each driver ----------
export function pageDrivers(k, S, h) {
  return Object.keys(DRIVERS).filter((d) => DRIVERS[d].to === k && driverShown(d, S)).map((d) => {
    const pend = !S.drivers[d], c = pend ? PENDING_CHIP : chip(level(d, S)), D = DRIVERS[d];
    const rows = researchFor(d, S).map((r) => researchRow(r, d, S, h)).concat(pendingResearch(d, S).map((r) => researchRow(r, d, S, h)));
    return { name: driverName(d), from: NODES[D.from].num + ' ' + NODES[D.from].name, goFrom: () => h.select({ t: 'n', id: D.from }), go: () => h.select({ t: 'e', id: d }),
      c: c, stmt: D.stmt, research: rows, hasResearch: rows.length > 0, noResearch: rows.length === 0 && !pend, pend: pend };
  });
}
export function pageFeeds(k, S, h) {
  const out = [];
  DEF_LINKS.forEach((l) => { if (l.from === k && S.formulas[l.to]) out.push({ label: NODES[l.to].num + ' ' + NODES[l.to].name, how: 'By definition', go: () => h.select({ t: 'n', id: l.to }) }); });
  Object.keys(DRIVERS).forEach((d) => { if (DRIVERS[d].from === k && driverShown(d, S)) out.push({ label: NODES[DRIVERS[d].to].num + ' ' + NODES[DRIVERS[d].to].name, how: driverName(d), go: () => h.select({ t: 'n', id: DRIVERS[d].to }) }); });
  return out;
}
export function pageVals(k, S, h, hov, H) {
  const P = panelVals({ t: 'n', id: k }, 'ev', S, h, H), nd = P.nd, N = NODES[k];
  const mb = moveBadge(k, S), w = N.notMeasured ? waitsOn(k, S) : null;
  const drivers = pageDrivers(k, S, h), feeds = pageFeeds(k, S, h);
  return Object.assign({}, P, {
    k: k, nbBg: N.goal ? '#16181D' : '#EEF0F3', nbFg: N.goal ? '#FFFFFF' : '#2B3038', drivers: drivers, hasDrivers: drivers.length > 0, noDrivers: drivers.length === 0 && !nd.hasFormula,
    feeds: feeds, hasFeeds: feeds.length > 0,
    move: mb, hasMove: mb.has, mvTip: mb.has ? mb.tip : [], mvTipOn: hov === 'mv', mvHover: () => h.hover('mv'),
    hasWait: !!w, waitName: w ? w.name : '', waitDue: w ? w.due : '',
    histN: P.log.length, qsN: P.qsList.length, hasQs: P.qsList.length > 0,
    showDrv: drivers.length > 0 || feeds.length > 0, feedsBd: drivers.length ? '1px solid #ECEEF1' : 'none', feedsPad: drivers.length ? '10px' : '0',
    showT: !!nd.t.has || !!nd.t.pending
  });
}
// ---------- Driver page: the panel's driver view laid out as one page ----------
export function driverPageVals(d, S, h, hov, H) {
  const P = panelVals({ t: 'e', id: d }, 'ev', S, h, H), lk = P.lk, D = DRIVERS[d];
  const shown = driverShown(d, S);
  return Object.assign({}, P, {
    drvShown: shown, drvMissing: !shown, goBack: () => h.select({ t: 'n', id: D.to }), backLabel: NODES[D.to].num + ' ' + NODES[D.to].name,
    showRests: lk.hasRT || lk.hasRI, hasQs: P.qsList.length > 0, histN: P.log.length,
    hasResearch: lk.research.length > 0
  });
}
// ---------- Drivers view: every driver by how sure the company is, with its strongest research ----------
export function sureness(d, S) {
  if (!S.drivers[d]) return -2;
  const lv = level(d, S); if (!lv || lv.key === 'untested') return 0;
  return lv.dir === 'against' ? -1 : lv.rung;
}
export function driverList(S, sel, h) {
  const ids = Object.keys(DRIVERS).filter((d) => driverShown(d, S));
  ids.sort((a, b) => sureness(b, S) - sureness(a, S));
  return ids.map((d) => {
    const D = DRIVERS[d], pend = !S.drivers[d], c = pend ? PENDING_CHIP : chip(level(d, S)), s = pend ? null : strongest(d, S);
    const ro = restsOnDriver(d, S), warn = ro.targets.concat(ro.inits).some((x) => x.r.weakest === d && x.r.against);
    const on = !!sel && sel.t === 'e' && sel.id === d;
    return { id: d, name: driverName(d), from: NODES[D.from].name, to: NODES[D.to].name, c: c,
      finding: s ? testOf(s, d).finding : '', hasFinding: !!s, warn: warn, warnText: 'A target or initiative rests on it',
      bd: on ? '#2457D6' : '#E3E5E9', ring: on ? '0 0 0 1px #2457D6' : 'none', pick: () => h.select({ t: 'e', id: d }) };
  });
}
// ---------- Learning agenda: ranked questions with their answers and the research done and planned ----------
export const FACT_CHIP = { label: 'Fact finding', fg: '#4A5058', bg: '#F2F3F5', bd: '#E3E5E9', dots: [], hasDots: false };
export function strengthChip(A) {
  let g = 0; A.cites.forEach((r) => { g = Math.max(g, rungOf(r) || 0); });
  if (!g) return FACT_CHIP;
  const c = chip({ key: LEVELS[g], rung: g, dir: 'for' }); c.label = RWORD[g]; return c;
}
export function qResearch(q, S, h) {
  const A = S.answers[q], cites = A ? A.cites : [], about = QUESTIONS[q].about;
  const forQ = (r) => (RESEARCH[r].qs || []).indexOf(q) >= 0 || cites.indexOf(r) >= 0;
  const done = current(S).filter(forQ), pend = pendingChanges(S, (c) => c.k === 'accept' && forQ(c.r)).map((x) => x.c.r).filter((r) => done.indexOf(r) < 0);
  return done.concat(pend).map((r) => {
    const R = RESEARCH[r];
    if (R.describes) return { id: r, c: FACT_CHIP, finding: R.describes.finding, effect: '', method: R.method, how: R.how, sample: R.sample, held: [], hasHeld: false,
      hasCaveat: !!R.caveat, caveat: R.caveat || '', by: authorText(r) + ', ' + dshow(R.date), link: R.by === 'agent' ? r + ' query and output' : R.doc || 'Document',
      pending: !S.accepted[r], replaces: '', hasReplaces: false, drv: NODES[R.describes.n].num + ' ' + NODES[R.describes.n].name };
    const t = R.tests.find((x) => about.indexOf(x.d) >= 0) || R.tests[0];
    return Object.assign(researchRow(r, t.d, S, h), { drv: driverName(t.d) });
  });
}
export function qTags(x) {
  const t = [];
  if (x.state === 'partly') t.push({ f: 'Partly answered' });
  if (x.byData && x.state !== 'answered') t.push({ f: 'Asked by the data' });
  x.flags.forEach((f) => t.push({ f: f }));
  return t;
}
export const GREY_CHIP = { fg: '#3D4350', bg: '#F2F3F5', bd: '#E3E5E9', dots: [], hasDots: false };
export const STATUS_ORDER = ['Answer proposed', 'Up next', 'Research planned', 'Waiting on data', 'New research'];
export function statusChip(x, A) {
  if (x.state === 'answered') return x.flags.indexOf('New research') >= 0 ? Object.assign({ label: 'New research' }, GREY_CHIP) : strengthChip(A);
  const f = STATUS_ORDER.find((s) => x.flags.indexOf(s) >= 0);
  return Object.assign({ label: f || (x.state === 'partly' ? 'Partly answered' : 'Open') }, GREY_CHIP);
}
export function qMatches(q, text) {
  if (!text) return true;
  const Q = QUESTIONS[q], words = [q, Q.text].concat(Q.about.map((a) => (NODES[a] ? NODES[a].num + ' ' + NODES[a].name : driverName(a) + ' ' + NODES[DRIVERS[a].from].name + ' ' + NODES[DRIVERS[a].to].name)));
  const hay = words.join(' ').toLowerCase();
  return text.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.indexOf(w) >= 0);
}
export function agendaVals(S, sel, h, find) {
  const Q0 = questionsAt(S), selQ = sel && sel.t === 'q' ? sel.id : null;
  const Q = { open: Q0.open.filter((x) => qMatches(x.q, find)), done: Q0.done.filter((x) => qMatches(x.q, find)) };
  const row = (x) => {
    const on = x.q === selQ, A = S.answers[x.q], tags = qTags(x);
    return { q: x.q, text: x.text, chain: x.chain && x.state !== 'answered', hasRank: !!x.rank && x.state !== 'answered', rank: 'Rank ' + x.rank,
      tags: tags, hasTags: tags.length > 0 || (x.chain && x.state !== 'answered') || (!!x.rank && x.state !== 'answered'),
      answer: x.answer, s: A ? strengthChip(A) : FACT_CHIP, st: statusChip(x, A),
      bd: on ? '#2457D6' : '#E3E5E9', ring: on ? '0 0 0 1px #2457D6' : 'none', pick: () => h.select({ t: 'q', id: x.q }) };
  };
  let qd = {};
  if (selQ) {
    const x = questionView(selQ, S), A = S.answers[selQ], tags = qTags(x).filter((t) => t.f !== 'Partly answered' && t.f !== 'Asked by the data');
    const about = QUESTIONS[selQ].about.map((a) => {
      if (NODES[a]) return { code: NODES[a].num, label: NODES[a].name, live: true, dead: false, go: () => h.select({ t: 'n', id: a }) };
      const live = driverShown(a, S);
      return { code: driverName(a), label: NODES[DRIVERS[a].from].name + ' → ' + NODES[DRIVERS[a].to].name, live: live, dead: !live, go: () => live && h.select({ t: 'e', id: a }) };
    });
    const planned = x.planned.map((i) => ({ who: INITIATIVES[i].owner, what: INITIATIVES[i].name, when: INITIATIVES[i].due ? 'Due ' + ymShow(INITIATIVES[i].due) : '' }));
    if (x.upNext) {
      const q = queueAt(S), qi = q.findIndex((it) => QUESTIONS[selQ].about.indexOf(it.id) >= 0);
      planned.push({ who: 'The agent', what: 'Up next for run ' + nextRun(S), when: (qi + 1) + ord(qi + 1) + ' of ' + q.length + ' in the queue' });
    }
    const research = qResearch(selQ, S, h), log = historyRows(selQ, S, h);
    qd = { q: selQ, text: x.text, asked: x.askedBy + ', ' + x.asked, state: x.stateWord,
      sfg: x.state === 'answered' ? '#4A5058' : '#16181D', sbg: x.state === 'answered' ? '#F2F3F5' : x.state === 'partly' ? '#E9EBEE' : '#FFFFFF', sbd: x.state === 'open' ? '#9AA0A8' : 'transparent',
      chain: x.chain && x.state !== 'answered', hasRank: !!x.rank && x.state !== 'answered', rank: 'Rank ' + x.rank, tags: tags,
      hasTags: tags.length > 0 || (x.chain && x.state !== 'answered') || (!!x.rank && x.state !== 'answered'),
      about: about, hasAnswer: !!A, answer: A ? A.text : '', s: A ? strengthChip(A) : FACT_CHIP, answered: A ? dshow(A.date) : '',
      research: research, noResearch: research.length === 0, planned: planned, hasPlanned: planned.length > 0, log: log, hasLog: log.length > 0 };
  }
  return { openRows: Q.open.map(row), doneRows: Q.done.map(row), hasOpen: Q.open.length > 0, hasDone: Q.done.length > 0,
    openCount: Q.open.length, doneCount: Q.done.length, qd: qd, noMatch: !Q.open.length && !Q.done.length };
}
