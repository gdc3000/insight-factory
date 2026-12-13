import fs from 'node:fs';
import path from 'node:path';
import { load } from 'js-yaml';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The views read the tree's files as the agent writes them: the proposal log, research, questions,
// runs, and metric JSON. TREE_DIR points at them; until the agent runs (milestone 6), it's the fixture.
const TREE_DIR = path.resolve(process.env.TREE_DIR || path.join(import.meta.dirname, '..', 'fixture'));

function treeData() {
  const id = 'virtual:tree-data';
  const resolved = '\0' + id;
  return {
    name: 'tree-data',
    resolveId: (source) => (source === id ? resolved : null),
    load(source) {
      if (source !== resolved) return null;
      const read = (rel) => {
        const file = path.join(TREE_DIR, rel);
        this.addWatchFile(file);
        return fs.readFileSync(file, 'utf8');
      };
      const yaml = (rel) => load(read(rel));
      const research = fs.readdirSync(path.join(TREE_DIR, 'tree', 'research'))
        .filter((d) => fs.existsSync(path.join(TREE_DIR, 'tree', 'research', d, 'research.yaml')))
        .map((d) => yaml(path.join('tree', 'research', d, 'research.yaml')));
      const metrics = {};
      fs.readdirSync(path.join(TREE_DIR, 'metrics')).filter((f) => f.endsWith('.json')).forEach((f) => {
        const m = JSON.parse(read(path.join('metrics', f)));
        metrics[m.name] = m;
      });
      const data = {
        proposals: yaml('tree/proposals.yaml'),
        questions: yaml('tree/questions.yaml'),
        runs: yaml('tree/runs.yaml'),
        research,
        metrics,
      };
      return 'export default ' + JSON.stringify(data) + ';';
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [react(), treeData()],
});
