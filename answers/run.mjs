// Asks the answers server, judges (judge.mjs), and writes _site/answers.json for the app. node answers/run.mjs <server> <out file>
// Whatever goes wrong, the file that is live now stays: nobody's map changes because a server was busy.
import fs from 'node:fs';
import { PARTS, judge, strange } from './judge.mjs';

const [, , server, out] = process.argv, LIVE = 'https://satyam8h.github.io/disha-live-data/answers.json';
if (!server) { console.log('answers: no server yet'); process.exit(0); }
const get = async (url) => { const r = await fetch(url, { signal: AbortSignal.timeout(30000) }); if (!r.ok) throw Object.assign(new Error(`${url} says ${r.status}`), { status: r.status }); return r.json(); };
const keep = (d) => fs.writeFileSync(out, JSON.stringify(d));

let before = null;
try { before = await get(`${LIVE}?${Date.now()}`); } catch (e) { if (e.status !== 404) { console.log(`::warning::answers: ${e.message}. The app does without until the next build`); process.exit(0); } }
try {
  const tallies = [];
  for (const part of PARTS) tallies.push(await get(`${server}/tally/${part}`));
  const ignore = new Set(fs.readFileSync(new URL('./ignore.txt', import.meta.url), 'utf8').split('\n').map((l) => l.split('#')[0].trim()).filter(Boolean));
  const now = { v: 1, built: new Date().toISOString(), ...judge(tallies, ignore) };
  if (strange(now, before)) throw new Error(`${now.gone.length} gone and ${Object.keys(now.moved).length} moved at once. If that is right, delete this check for one run`);
  keep(now);
  console.log(`answers: ${now.here.length} sure, ${now.doubt.length} in doubt, ${now.gone.length} gone, ${Object.keys(now.moved).length} moved`);
} catch (e) {
  console.log(`::warning::answers: ${e.message}. Keeping the last file`);
  if (before) keep(before);
}
