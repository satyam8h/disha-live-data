// "Add a missing place" in the Disha app: fetches the places that the reviewer let through from the server
// (tools/places/worker.js of github.com/satyam8h/disha-maps) and writes _site/added.json for the app.
// node added/run.mjs <server> <out file>
// Whatever goes wrong, the file that is live now stays: nobody's map changes because a server was busy.
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';

const LIVE = 'https://satyam8h.github.io/disha-live-data/added.json';

/** Only what is whole and in India. Throws if the answer is not a list of places at all. */
export function proper(d) {
  if (d?.v !== 1 || !Array.isArray(d.p)) throw new Error('not a list of places');
  const seen = new Set();
  return { v: 1, built: new Date().toISOString(), p: d.p.filter((r) => {
    if (!Array.isArray(r) || !/^u[0-9a-f]{24}$/.test(r[0]) || seen.has(r[0])) return false;
    const [id, lat, lon, tags] = r;
    if (!(lat > 6 && lat < 37.6 && lon > 68 && lon < 97.6) || typeof tags?.name !== 'string' || !tags.name || !Object.values(tags).every((v) => typeof v === 'string' && v.length < 100)) return false;
    seen.add(id);
    return true;
  }).map(([id, lat, lon, tags]) => [id, lat, lon, tags]),
  // opening hours that people gave for places that were on the map already
  h: Object.fromEntries(Object.entries(d.h && typeof d.h === 'object' ? d.h : {}).filter(([id, v]) => /^([nwr]\d{1,14}|o[0-9a-f]{32}|g[a-z]{1,2}\d{1,8})$/.test(id) && typeof v === 'string' && /^(24\/7|[A-Za-z,-]{2,30} \d\d:\d\d-\d\d:\d\d)$/.test(v))) };
}
/** All gone at once is more likely a broken server than a decision. */
export const strange = (now, before) => (now.p.length === 0 && (before?.p?.length || 0) > 20) || (Object.keys(now.h || {}).length === 0 && Object.keys(before?.h || {}).length > 20);

async function run(server, out) {
  const get = async (url) => { const r = await fetch(url, { signal: AbortSignal.timeout(30000) }); if (!r.ok) throw Object.assign(new Error(`${url} says ${r.status}`), { status: r.status }); return r.json(); };
  const keep = (d) => fs.writeFileSync(out, JSON.stringify(d));
  let before = null;
  try { before = await get(`${LIVE}?${Date.now()}`); } catch (e) { if (e.status !== 404) console.log(`::warning::added places: ${e.message}`); }
  try {
    const now = proper(await get(`${server}/added`));
    if (strange(now, before)) throw new Error(`all of them are gone (${before.p.length} places, ${Object.keys(before.h || {}).length} hours). If that is right, delete this check for one run`);
    keep(now);
    console.log(`added places: ${now.p.length}, opening hours: ${Object.keys(now.h).length}`);
  } catch (e) {
    console.log(`::warning::added places: ${e.message}. Keeping the last file`);
    if (before) keep(before);
  }
}
if (import.meta.url === pathToFileURL(process.argv[1] || '').href) await run(process.argv[2], process.argv[3]);
