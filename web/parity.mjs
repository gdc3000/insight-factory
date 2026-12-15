// Prints what the views compute at every step of the as-of picker: the constraint chain and what its first link
// costs, each target's pace, each node's unusual moves, and the agent's queue. server/check_parity.py compares it
// with agent/tree.py. It loads the views' model through Vite with the same tree data the build reads, so COMPANY
// and TREE_DIR pick the tree as they do for the build.
//
//     COMPANY=control node web/parity.mjs
import path from 'node:path';
import { createServer } from 'vite';

const root = import.meta.dirname;
const server = await createServer({
  root, configFile: path.join(root, 'vite.config.js'), logLevel: 'silent', appType: 'custom',
  server: { middlewareMode: true, hmr: false, watch: null }, optimizeDeps: { noDiscovery: true },
});
try {
  const M = await server.ssrLoadModule('/src/model/model.js');
  const { ymOf } = await server.ssrLoadModule('/src/model/load.js');
  const num = (k) => Number(String(k).slice(1));
  const steps = M.STEPS.map((st) => {
    const S = M.stateAt(st.i), ch = M.chainAt(S), pace = {}, moves = {};
    Object.keys(S.targets).forEach((k) => {
      const p = M.paceOf(k, S);
      if (p) pace[num(k)] = { status: p.status, gap: p.gap, pace: p.paceValue, latest: p.latest, month: ymOf(p.month) };
    });
    Object.keys(S.nodes).forEach((k) => {
      const list = M.movesOf(k, S).list;
      if (list.length) moves[num(k)] = list.map((mv) => ymOf(mv.month));
    });
    return {
      date: st.date, kind: st.kind, through: S.through ? ymOf(S.through) : null,
      chain: ch ? { nodes: ch.nodes.map(num), cost: ch.cost } : null, pace, moves,
      queue: M.queueAt(S).map((x) => (x.kind === 'node' ? 'move ' + num(x.id) : x.id)),
    };
  });
  process.stdout.write(JSON.stringify(steps) + '\n');
} finally {
  await server.close();
}
