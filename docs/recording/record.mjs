// Record the README's demo: drive the built views through SHOTS, hold each shot for as long as its narration
// clip runs, and combine the video and the narration into build/demo.mp4.
//
//     uv run docs/recording/voice.py      first, to write build/clips.json
//     node docs/recording/record.mjs      needs web/dist (npm run build in web/) and ffmpeg
//
// Each shot in SHOTS matches one paragraph of narration.md, in order.
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright';

const HERE = import.meta.dirname;
const WEB = path.join(HERE, '..', '..', 'web');
const BUILD = path.join(HERE, 'build');
const PORT = 4174;
const BASE = `http://localhost:${PORT}`;
const STACK = pathToFileURL(path.join(HERE, 'stack.html')).href;
const SIZE = { width: 1280, height: 800 };
const GAP = 700; // ms of quiet after each clip before the next shot starts

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const inTree = (p, name) => p.locator('.react-flow').getByText(name, { exact: true }).first();
// Switch views by the hash alone: a page load would reset the as-of step, which lives in React state.
const view = (p, hash) => p.evaluate((h) => { location.hash = h; }, hash);

async function asOf(p, date) {
  await p.getByText('As of').click();
  await wait(900);
  await p.getByText(date, { exact: true }).click();
}

async function select(p, name, tab) {
  await inTree(p, name).click();
  if (tab) {
    await wait(500);
    await p.getByRole('tablist', { name: 'Details' }).getByText(tab, { exact: true }).click();
  }
}

// Each shot gets the page and its clip's length in ms, and returns once its last action is done.
const SHOTS = [
  // The problem: the metrics as a dashboard (set up before the clock starts), then the drafted tree.
  async (p, ms) => {
    await wait(ms * 0.42);
    await view(p, '#/');
  },
  async (p) => {
    await asOf(p, 'Jan 7, 2026');
  },
  // A tour of the app as it stands now.
  async (p, ms) => {
    await wait(ms * 0.78);
    await select(p, 'Churned ARR');
  },
  async (p, ms) => {
    await view(p, '#/metrics');
    await wait(ms * 0.55);
    await p.getByText('New ARR', { exact: true }).first().click();
  },
  async (p) => {
    await view(p, '#/drivers');
  },
  async (p) => {
    await view(p, '#/agenda');
  },
  // Rewind, and how it got there.
  async (p) => {
    await view(p, '#/');
    await wait(400);
    await asOf(p, 'Jul 3, 2025');
  },
  async (p, ms) => {
    await asOf(p, 'Jul 4, 2025');
    await wait(ms * 0.45);
    await select(p, 'Bug reports per account', 'Target');
  },
  async (p, ms) => {
    await asOf(p, 'Jan 5, 2026');
    await wait(ms * 0.3);
    await select(p, 'New ARR', 'Drivers');
  },
  async (p, ms) => {
    await asOf(p, 'Jan 7, 2026');
    await wait(ms * 0.55);
    await select(p, 'Weekly active usage', 'Drivers');
  },
  async (p, ms) => {
    await p.goto(`${BASE}/#/driver/${encodeURIComponent('9→7')}`);
    await wait(ms * 0.35);
    await p.getByText('Method', { exact: true }).first().click();
  },
  async (p) => {
    await p.goto(`${BASE}/control/#/driver/${encodeURIComponent('10→8')}`);
  },
  async (p) => {
    await view(p, '#/');
    await wait(600);
    await p.getByText('As of').click();
  },
  // How it's built, on docs/recording/stack.html.
  async (p) => {
    await p.goto(`${STACK}#data`);
  },
  async (p, ms) => {
    await view(p, '#agent');
    await wait(ms * 0.5);
    await view(p, '#tree');
  },
  async (p) => {
    await view(p, '#onboard');
  },
];

// --bypass-lock lets this run beside another preview of the views, such as make demo's.
async function serve() {
  const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort', '--bypass-lock'], { cwd: WEB, stdio: 'ignore' });
  for (let i = 0; i < 50; i++) {
    try {
      if ((await fetch(BASE)).ok) return server;
    } catch {}
    await wait(200);
  }
  server.kill();
  throw new Error(`vite preview didn't start on port ${PORT}`);
}

async function main() {
  const { clips } = JSON.parse(fs.readFileSync(path.join(BUILD, 'clips.json'), 'utf8'));
  if (clips.length !== SHOTS.length) throw new Error(`narration.md has ${clips.length} paragraphs and SHOTS has ${SHOTS.length}`);
  if (!fs.existsSync(path.join(WEB, 'dist', 'index.html'))) throw new Error('Build the views first: npm run build in web/');
  const server = await serve();
  const browser = await chromium.launch();
  try {
    const video = path.join(BUILD, 'video');
    fs.rmSync(video, { recursive: true, force: true });
    const context = await browser.newContext({ viewport: SIZE, recordVideo: { dir: video, size: SIZE } });
    const page = await context.newPage();
    const t0 = Date.now();
    await page.goto(BASE + '/');
    await page.locator('.react-flow').waitFor();
    await asOf(page, 'Jul 3, 2025');
    await view(page, '#/metrics');
    await wait(800);
    const starts = [];
    for (let i = 0; i < SHOTS.length; i++) {
      const start = Date.now(), ms = clips[i].seconds * 1000;
      starts.push(start - t0);
      await SHOTS[i](page, ms);
      await wait(Math.max(0, start + ms + GAP - Date.now()));
      console.log(`shot ${i + 1}: ${((Date.now() - start) / 1000).toFixed(1)} s`);
    }
    const end = Date.now() - t0;
    await context.close();
    const webm = await page.video().path();
    mux(webm, clips, starts, end);
  } finally {
    await browser.close();
    server.kill();
  }
}

// Trim the video to the first shot and lay each clip at its shot's start.
function mux(webm, clips, starts, end) {
  const from = starts[0] / 1000, out = path.join(BUILD, 'demo.mp4');
  const inputs = clips.flatMap((c) => ['-i', path.join(HERE, c.file)]);
  const delays = clips.map((c, i) => `[${i + 1}:a]adelay=${starts[i] - starts[0]}:all=1[a${i}]`).join(';');
  const mix = clips.map((c, i) => `[a${i}]`).join('') + `amix=inputs=${clips.length}:normalize=0[a]`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-ss', String(from), '-t', String((end - starts[0]) / 1000), '-i', webm,
    ...inputs, '-filter_complex', `${delays};${mix}`, '-map', '0:v', '-map', '[a]',
    '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
    '-movflags', '+faststart', out]);
  console.log(`${out}: ${((end - starts[0]) / 1000).toFixed(1)} s, ${(fs.statSync(out).size / 1e6).toFixed(1)} MB`);
}

await main();
