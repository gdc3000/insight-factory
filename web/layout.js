// Lays the tree out for the desktop canvas when the page builds: node positions, link routes, where each driver's
// pill sits, and the canvas size. LAYOUT maps each node to [left, top, width, height, lines in its name]. It lays out
// every node and driver the log ever holds, approved or pending, so nothing moves as the as-of picker steps through
// dates. Links run up from the node that feeds to the node it feeds,
// in right angles, as the mockups drew them.
import ELK from 'elkjs/lib/elk.bundled.js';

export const NODE_W = 184, MAX_W = 232, GOAL_W = 220, NODE_H = 56, LINE_H = 17;
// A long name widens its box up to MAX_W, then wraps to more lines. The build can't measure text, so it estimates the
// name's width in the canvas's 14px semibold Inter (about 9.5px a capital and 7.2px for anything else) and errs wide.
// A box adds its padding and number badge around the name.
const CAP_W = 9.5, CHAR_W = 7.2, BOX_EXTRA = 24 + 27 + 6, WRAP_ROOM = 0.85;
export function nodeBox(name, goal) {
  if (goal) return { w: GOAL_W, h: NODE_H, lines: 1 };
  const text = [...String(name)].reduce((w, ch) => w + (/[A-Z]/.test(ch) ? CAP_W : CHAR_W), 0);
  if (text + BOX_EXTRA <= MAX_W) return { w: Math.max(NODE_W, Math.ceil(text + BOX_EXTRA)), h: NODE_H, lines: 1 };
  const lines = Math.ceil(text / ((MAX_W - BOX_EXTRA) * WRAP_ROOM));
  return { w: MAX_W, h: NODE_H + (lines - 1) * LINE_H, lines };
}
const PILL_FROM_END = 24;
// The search box covers the canvas's top left corner up to here, so the goal starts to its right.
const GOAL_MIN_X = 312;

const key = (n) => 'n' + n;

// The nodes a formula adds up, without lagged terms such as {1}[-12].
function formulaChildren(src) {
  return [...String(src).matchAll(/\{(\d+)\}(?!\s*\[)/g)].map((m) => Number(m[1]));
}

export function treeGraph(proposals) {
  const nodes = [], links = [];
  const live = proposals.filter((p) => p.status !== 'rejected');
  live.forEach((p) => p.changes.forEach((c) => {
    const x = c.add_node;
    if (!x || nodes.some((n) => n.num === x.node)) return;
    nodes.push({ num: x.node, goal: !!x.goal, ...nodeBox(x.name, x.goal) });
    formulaChildren(x.formula || '').filter((n) => n !== x.node)
      .forEach((n) => links.push({ id: 'l' + n + '_' + x.node, from: n, to: x.node, def: true }));
  }));
  live.forEach((p) => p.changes.forEach((c) => {
    const d = c.add_driver;
    if (d && !links.some((l) => l.id === d.driver)) {
      const [from, to] = d.driver.split('→').map(Number);
      links.push({ id: d.driver, from, to, def: false });
    }
  }));
  nodes.sort((a, b) => a.num - b.num);
  return { nodes, links };
}

// Where a driver's pill sits: on the last upright segment, just below the node it feeds, when that segment has
// room; otherwise at the middle of the longest segment.
function pillAt(pts) {
  const n = pts.length, a = pts[n - 2], b = pts[n - 1];
  if (a[0] === b[0] && Math.abs(a[1] - b[1]) >= 2 * PILL_FROM_END) return [b[0], b[1] + Math.sign(a[1] - b[1]) * PILL_FROM_END];
  let best = null;
  for (let i = 1; i < n; i++) {
    const p = pts[i - 1], q = pts[i], len = Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]);
    if (!best || len > best.len) best = { len, at: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2] };
  }
  return best.at;
}

export async function layoutTree(proposals) {
  const { nodes, links } = treeGraph(proposals);
  const graph = {
    id: 'tree',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': 'UP',
      'elk.edgeRouting': 'ORTHOGONAL',
      'elk.spacing.nodeNode': '32',
      'elk.layered.spacing.nodeNodeBetweenLayers': '48',
      'elk.spacing.edgeNode': '16',
      'elk.spacing.edgeEdge': '12',
      'elk.layered.spacing.edgeNodeBetweenLayers': '16',
      'elk.layered.considerModelOrder.strategy': 'NODES_AND_EDGES',
      'elk.layered.layering.strategy': 'LONGEST_PATH',
      'elk.layered.nodePlacement.strategy': 'BRANDES_KOEPF',
      'elk.layered.nodePlacement.bk.fixedAlignment': 'LEFTUP',
      'elk.padding': '[top=32,left=40,bottom=40,right=16]',
    },
    // A row's boxes line up at the top, so a name on two lines only makes its own box taller.
    children: nodes.map((n) => ({ id: key(n.num), width: n.w, height: n.h, layoutOptions: { 'elk.alignment': 'TOP' } })),
    edges: links.map((l) => ({ id: l.id, sources: [key(l.from)], targets: [key(l.to)] })),
  };
  const out = await new ELK().layout(graph);
  const goal = out.children.find((c) => nodes.find((n) => key(n.num) === c.id).goal);
  const dx = goal ? Math.max(0, Math.round(GOAL_MIN_X - goal.x)) : 0;
  const at = (p) => [Math.round(p.x) + dx, Math.round(p.y)];
  const LAYOUT = {}, ROUTES = {};
  out.children.forEach((c) => { LAYOUT[c.id] = at(c).concat([c.width, c.height, nodes.find((n) => key(n.num) === c.id).lines]); });
  out.edges.forEach((e) => {
    const s = e.sections[0];
    const pts = [s.startPoint, ...(s.bendPoints || []), s.endPoint].map(at);
    const l = links.find((x) => x.id === e.id);
    ROUTES[e.id] = l.def ? { pts } : { pts, pill: pillAt(pts).map(Math.round) };
  });
  return { LAYOUT, ROUTES, width: Math.ceil(out.width) + dx, height: Math.ceil(out.height) };
}
