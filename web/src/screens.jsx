// Each screen holds a view's state and handlers, as the approved mockup boards did, and renders the generated
// board for the layout. The as-of step is shared across views. On a desktop, each list view opens with its panel
// on the first thing it lists: the goal, the surest driver, or the top-ranked question. On a phone, nothing is open.
import { useMemo, useState } from 'react';
import { GOAL, NODES, DRIVERS } from './model/load.js';
import { STEPS, stateAt, onChain, questionsAt } from './model/model.js';
import { treeCanvas, focusSet, focusVals, tipVals, asOfVals, nextTab, panelVals, outlineRows, metricCards, driverList,
  agendaVals, pageVals, driverPageVals } from './model/views.js';
import TreeDesktop from './boards/TreeDesktop.jsx';
import TreePhone from './boards/TreePhone.jsx';
import MetricsDesktop from './boards/MetricsDesktop.jsx';
import MetricsPhone from './boards/MetricsPhone.jsx';
import PageDesktop from './boards/PageDesktop.jsx';
import PagePhone from './boards/PagePhone.jsx';
import DriversDesktop from './boards/DriversDesktop.jsx';
import DriversPhone from './boards/DriversPhone.jsx';
import AgendaDesktop from './boards/AgendaDesktop.jsx';
import AgendaPhone from './boards/AgendaPhone.jsx';

const NAV = {
  desktop: { on: 'font-weight: 600; color: #16181D; box-shadow: inset 0 -2px 0 #16181D', off: 'font-weight: 500; color: #5B616B; box-shadow: none' },
  phone: { on: 'background: #FFFFFF; box-shadow: 0 1px 2px rgba(22,24,29,.1); font-weight: 600; color: #16181D', off: 'background: transparent; box-shadow: none; font-weight: 500; color: #4A5058' }
};

export function pageHref(sel) {
  if (!sel) return '#/';
  return sel.t === 'n' ? '#/metric/' + NODES[sel.id].num : '#/driver/' + encodeURIComponent(sel.id);
}

function useBoard() {
  const [st, set] = useState({});
  return [st, (patch) => set((s) => Object.assign({}, s, patch))];
}

function asOfBlock(si, S0, setS, setStep) {
  const asOf = (i) => { setStep(i); setS({ asOpen: false }); };
  return { asOf, vals: { asLabel: STEPS[si].label, asOpen: !!S0.asOpen, toggleAsOf: () => setS({ asOpen: !S0.asOpen }), asOfGroups: asOfVals(si, asOf) } };
}

const sheetOn = (S0, sel) => (S0.sheet !== undefined ? S0.sheet && !!sel : !!sel);

export function TreeScreen({ phone, si, setStep }) {
  const [S0, setS] = useBoard();
  const S = useMemo(() => stateAt(si), [si]);
  const A = asOfBlock(si, S0, setS, setStep);
  const sel = S0.sel !== undefined ? S0.sel : (phone ? null : { t: 'n', id: GOAL });
  const tab = nextTab(S0.tab, sel);
  const select = (x) => setS({ sel: x, tab: nextTab(S0.tab, x), hov: null, sheet: true });
  const h = { select, setTab: (t) => setS({ tab: t }), asOf: A.asOf, hover: phone ? () => {} : (k) => setS({ hov: k }) };
  const F = focusSet(S0.fq, S), FF = F && F.hits.length ? F : null;
  const fx = focusVals(S0.fq, F || { hits: [], up: 0 }, (q) => setS({ fq: q }), () => setS({ fq: '' }));
  const P = panelVals(sel, tab, S, h, phone ? 64 : 80);
  if (phone) {
    const C = onChain(S).chain;
    const rows = outlineRows(S, sel, h, FF).map((r, i) => Object.assign(r, { hasGap: i === 0 && r.isGoal && !!C,
      gapText: C ? C.text.replace(/^Biggest gap: /, '') : '', gapPick: () => C && select({ t: 'n', id: C.first }) }));
    const v = Object.assign({ fx, rows, sheetOn: sheetOn(S0, sel), closeSheet: () => setS({ sheet: false }), pageHref: pageHref(sel) }, A.vals, P);
    return <TreePhone v={v} />;
  }
  const v = Object.assign({ tree: treeCanvas(S, sel, h, FF), fx, tip: tipVals(S0.hov, S), unhover: () => setS({ hov: null }), pageHref: pageHref(sel) }, A.vals, P);
  return <TreeDesktop v={v} />;
}

export function MetricsScreen({ phone, si, setStep }) {
  const [S0, setS] = useBoard();
  const S = useMemo(() => stateAt(si), [si]);
  const A = asOfBlock(si, S0, setS, setStep);
  const sel = S0.sel !== undefined ? S0.sel : (phone ? null : { t: 'n', id: GOAL });
  const tab = nextTab(S0.tab, sel);
  const h = { select: (x) => setS({ sel: x, tab: nextTab(S0.tab, x), sheet: true }), selectTab: (x, t) => setS({ sel: x, tab: t, sheet: true }),
    setTab: (t) => setS({ tab: t }), asOf: A.asOf, hover: (k) => setS({ hov: k }) };
  const q = S0.q || '', hide = !!S0.hide, cards = metricCards(S, sel, h, q, hide, S0.hov);
  const v = Object.assign({
    unhover: () => setS({ hov: null }), cards, noMatch: cards.length === 0, q, onQ: (e) => setS({ q: e.target.value }),
    hide, toggleHide: () => setS({ hide: !hide }), hideMark: hide ? '✓' : '', hideBg: hide ? '#16181D' : '#FFFFFF', hideFg: hide ? '#FFFFFF' : '#16181D',
    sheetOn: sheetOn(S0, sel), closeSheet: () => setS({ sheet: false }), pageHref: pageHref(sel)
  }, A.vals, panelVals(sel, tab, S, h, 80));
  return phone ? <MetricsPhone v={v} /> : <MetricsDesktop v={v} />;
}

export function PageScreen({ phone, si, setStep, page }) {
  const [S0, setS] = useBoard();
  const S = useMemo(() => stateAt(si), [si]);
  const A = asOfBlock(si, S0, setS, setStep);
  const go = (x) => { setS({ hov: null }); window.location.hash = pageHref(x); };
  const h = { select: go, selectTab: go, setTab: () => {}, asOf: A.asOf, hover: (x) => setS({ hov: x }) };
  const nav = phone ? NAV.phone : NAV.desktop, NS = (on) => ({ cur: on ? 'page' : 'false', st: on ? nav.on : nav.off });
  const H = phone ? 140 : 200;
  const base = Object.assign({ navM: NS(page.t === 'n'), navD: NS(page.t === 'e'), unhover: () => setS({ hov: null }), isNode: page.t === 'n', isDrv: page.t === 'e' }, A.vals);
  const v = Object.assign(base, page.t === 'n' ? pageVals(page.id, S, h, S0.hov, H) : driverPageVals(page.id, S, h, S0.hov, H));
  return phone ? <PagePhone v={v} /> : <PageDesktop v={v} />;
}

export function DriversScreen({ phone, si, setStep }) {
  const [S0, setS] = useBoard();
  const S = useMemo(() => stateAt(si), [si]);
  const A = asOfBlock(si, S0, setS, setStep);
  const first = phone ? null : driverList(S, null, {})[0];
  const sel = S0.sel !== undefined ? S0.sel : (first ? { t: 'e', id: first.id } : null);
  const tab = nextTab(S0.tab, sel);
  const h = { select: (x) => setS({ sel: x, tab: nextTab(S0.tab, x), sheet: true }), selectTab: (x, t) => setS({ sel: x, tab: t, sheet: true }),
    setTab: (t) => setS({ tab: t }), asOf: A.asOf, hover: () => {} };
  const v = Object.assign({ rows: driverList(S, sel, h), sheetOn: sheetOn(S0, sel), closeSheet: () => setS({ sheet: false }), pageHref: pageHref(sel) },
    A.vals, panelVals(sel, tab, S, h, 80));
  return phone ? <DriversPhone v={v} /> : <DriversDesktop v={v} />;
}

export function AgendaScreen({ phone, si, setStep }) {
  const [S0, setS] = useBoard();
  const S = useMemo(() => stateAt(si), [si]);
  const A = asOfBlock(si, S0, setS, setStep);
  const top = phone ? null : questionsAt(S).open[0];
  let sel = S0.sel !== undefined ? S0.sel : (top ? { t: 'q', id: top.q } : null);
  if (sel && sel.t === 'q' && S.asked.indexOf(sel.id) < 0) sel = null;
  const select = (x) => {
    const prev = sel;
    const fromQ = x && x.t !== 'q' ? (prev && prev.t === 'q' ? prev.id : S0.fromQ || null) : null;
    setS({ sel: x, tab: nextTab(S0.tab, x && x.t !== 'q' ? x : null), sheet: true, fromQ });
  };
  const ps = sel && sel.t !== 'q' ? sel : null, tab = nextTab(S0.tab, ps);
  const h = { select, selectTab: (x, t) => setS({ sel: x, tab: t, sheet: true }), setTab: (t) => setS({ tab: t }), asOf: A.asOf, hover: () => {} };
  const v = Object.assign({
    isQ: !!sel && sel.t === 'q', hasBack: !!ps && !!S0.fromQ, backLabel: 'Back to ' + (S0.fromQ || ''), goBack: () => select({ t: 'q', id: S0.fromQ }),
    sheetOn: sheetOn(S0, sel), closeSheet: () => setS({ sheet: false }), find: S0.find || '', onFind: (e) => setS({ find: e.target.value }), pageHref: pageHref(ps)
  }, A.vals, agendaVals(S, sel, h, S0.find || ''), panelVals(ps, tab, S, h, 80));
  return phone ? <AgendaPhone v={v} /> : <AgendaDesktop v={v} />;
}

export function pageFromRoute(kind, id) {
  if (kind === 'metric') {
    const k = 'n' + id;
    return NODES[k] ? { t: 'n', id: k } : null;
  }
  return DRIVERS[id] ? { t: 'e', id } : null;
}
