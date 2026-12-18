import fs from 'node:fs';
import path from 'node:path';
import { load } from 'js-yaml';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { layoutTree } from './layout.js';

// The views read the tree's files as the agent writes them: the proposal log, research, questions, runs, and
// the metric JSON agent/export_metrics.py writes. COMPANY picks trees/<company> (trap by default); TREE_DIR
// points at any other tree folder, such as an eval's scratch copy.
const REPO = path.join(import.meta.dirname, '..');
const COMPANY = process.env.COMPANY || 'trap';
const TREE_DIR = path.resolve(process.env.TREE_DIR || path.join(REPO, 'trees', COMPANY));

// The company's name, from the strategy memo's title, such as "Crewbook strategy memo, 2025". It reads the
// generator's template rather than companies/, which git ignores, so the views build from a fresh clone.
function companyName() {
  const m = /#\s+(.+?)\s+strategy memo/.exec(fs.readFileSync(path.join(REPO, 'generator', 'memo.py'), 'utf8'));
  return m ? m[1] : 'Demo company';
}

function treeData() {
  const id = 'virtual:tree-data';
  const resolved = '\0' + id;
  return {
    name: 'tree-data',
    resolveId: (source) => (source === id ? resolved : null),
    async load(source) {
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
      const proposals = yaml('tree/proposals.yaml');
      const data = {
        company: { name: companyName(), chip: COMPANY === 'control' ? 'Demo data, control' : 'Demo data' },
        proposals,
        questions: yaml('tree/questions.yaml'),
        runs: yaml('tree/runs.yaml'),
        research,
        metrics,
        layout: await layoutTree(proposals),
      };
      return 'export default ' + JSON.stringify(data) + ';';
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [react(), treeData()],
});
