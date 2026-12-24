// node places/alerts.mjs <alerts.geojsonseq> <out folder>
// Things on the road a driver wants to know about a little before: railway crossings, toll plazas,
// speed breakers and rumble strips. Disha loads the squares its route goes through.
//
//   index.json      { v, built, osm, counts, size, squares: "x_y x_y ..." }
//   <x>_<y>.json    { x: [lat, lon, lat, lon, ...], t: [...], b: [...], r: [...] } in 1/100000 degree
//
// Environment: OSM_DATE (how old the map data is).

import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { pathToFileURL } from 'node:url';
import { readPlace } from './lib.mjs';

export const SIZE = 0.5; // degrees, about 55 km
const LEAST = { x: 30000, t: 1500, b: 3500, r: 2500 }; // a broken download must not replace good data

/** x railway crossing, t toll plaza, b speed breaker, r rumble strips; null for anything else. */
export function kindOf(id, tags) {
  if (tags.barrier === 'toll_booth') return 't'; // (a line or an area too: its middle)
  if (id[0] !== 'n') return null;
  if (tags.railway === 'level_crossing') return 'x';
  if (['bump', 'hump', 'table', 'mini_bumps', 'cushion'].includes(tags.traffic_calming)) return 'b';
  return tags.traffic_calming === 'rumble_strip' ? 'r' : null;
}

export async function buildAlerts(input, out, { osmDate = '', least = {} } = {}) {
  const squares = new Map(), counts = { x: 0, t: 0, b: 0, r: 0 }, seen = new Set();
  for await (const line of readline.createInterface({ input: fs.createReadStream(input), crlfDelay: Infinity })) {
    if (!line.trim()) continue;
    const p = readPlace(line);
    const kind = p && kindOf(p[0], p[3]);
    if (!kind || seen.has(p[0])) continue; // a closed line comes as an area too
    seen.add(p[0]);
    const [, lat, lon] = p;
    const key = `${Math.floor(lon / SIZE)}_${Math.floor(lat / SIZE)}`;
    if (!squares.has(key)) squares.set(key, { x: [], t: [], b: [], r: [] });
    squares.get(key)[kind].push(Math.round(lat * 1e5), Math.round(lon * 1e5));
    counts[kind]++;
  }
  for (const k of Object.keys(least)) if (counts[k] < least[k]) throw new Error(`Only ${counts[k]} of "${k}", expected at least ${least[k]}`);
  fs.mkdirSync(out, { recursive: true });
  let bytes = 0, largest = 0;
  for (const [key, all] of squares) {
    const body = JSON.stringify(Object.fromEntries(Object.entries(all).filter(([, v]) => v.length)));
    fs.writeFileSync(path.join(out, `${key}.json`), body);
    bytes += body.length; largest = Math.max(largest, body.length);
  }
  fs.writeFileSync(path.join(out, 'index.json'), JSON.stringify({
    v: 1, built: new Date().toISOString(), osm: osmDate, counts, size: SIZE,
    credit: '© OpenStreetMap contributors', licence: 'ODbL 1.0, https://opendatacommons.org/licenses/odbl/1-0/',
    squares: [...squares.keys()].sort().join(' '),
  }));
  return { counts, squares: squares.size, bytes, largest };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(await buildAlerts(process.argv[2], process.argv[3], { osmDate: process.env.OSM_DATE, least: LEAST }), null, 1));
}
