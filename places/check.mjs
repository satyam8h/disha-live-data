// node places/check.mjs <folder with index.json> [report.json]
// Searches every category in Indian metros, small towns and villages with the app's own code
// (APP is the path to disha-maps), reading the files that were just built. With LIVE=1 it also asks
// the backup services the same thing in a few places. Fails when a metro misses something basic.

import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export const SPOTS = [
  ['metro', 'Delhi, Connaught Place', 28.6315, 77.2167], ['metro', 'Mumbai, Andheri', 19.1197, 72.8468], ['metro', 'Bengaluru, Jayanagar', 12.93, 77.583],
  ['metro', 'Chennai, T Nagar', 13.0418, 80.2341], ['metro', 'Kolkata, Park Street', 22.5535, 88.352], ['metro', 'Hyderabad, Ameerpet', 17.4375, 78.4483],
  ['town', 'Sikar, Rajasthan', 27.6094, 75.1399], ['town', 'Bettiah, Bihar', 26.8028, 84.5031], ['town', 'Hassan, Karnataka', 13.0068, 76.0996],
  ['town', 'Kohima, Nagaland', 25.6701, 94.1077], ['town', 'Dharamshala, Himachal', 32.219, 76.3234], ['town', 'Karaikudi, Tamil Nadu', 10.0735, 78.7732],
  ['rural', 'Jawhar, Maharashtra', 19.91, 73.23], ['rural', 'Kaza, Spiti', 32.2276, 78.071], ['rural', 'Khavda, Kutch', 23.84, 69.72],
  ['rural', 'Araku, Andhra', 18.3273, 82.875], ['rural', 'near Gonda, UP', 27.05, 81.9], ['rural', 'Narayanpur, Chhattisgarh', 19.72, 81.25],
];
const BASIC = ['restaurants', 'cafes', 'fuel', 'atm', 'banks', 'pharmacy', 'hospital', 'grocery', 'hotels', 'worship', 'parks', 'transit'];

const load = (f) => import(pathToFileURL(path.resolve(process.env.APP, f)).href);
const { CATEGORIES } = await load('js/kinds.js');
const { CONFIG } = await load('js/config.js');
const { searchCategory } = await load('js/nearby.js');
const folder = path.resolve(process.argv[2]);

const real = globalThis.fetch;
let traffic = { files: 0, bytes: 0 };
globalThis.fetch = async (url, init = {}) => {
  url = String(url);
  if (CONFIG.places.more && url.startsWith(CONFIG.places.more)) return new Response('', { status: 404 }); // this is about OpenStreetMap's own
  if (!url.startsWith(CONFIG.places.data)) return real(url, { ...init, headers: { ...init.headers, 'User-Agent': 'disha-live-data places check (github.com/satyam8h/disha-live-data)' } });
  const file = path.join(folder, url.slice(CONFIG.places.data.length));
  if (!fs.existsSync(file)) return new Response('', { status: 404 });
  const body = fs.readFileSync(file);
  if (!file.endsWith('index.json')) { traffic.files++; traffic.bytes += body.length; }
  return new Response(body);
};

const problems = [], rows = [];

// Everywhere in India the files must answer by themselves, also where nothing is mapped; abroad they must not.
const INSIDE = { Leh: [34.16, 77.58], Tawang: [27.59, 91.87], 'Port Blair': [11.62, 92.73], Kanyakumari: [8.09, 77.55], Bhuj: [23.25, 69.67], Gangtok: [27.33, 88.61], Ganganagar: [29.92, 73.88], Agartala: [23.83, 91.28], Kavaratti: [10.57, 72.64], Raxaul: [26.98, 84.85] };
const ABROAD = { Kathmandu: [27.7, 85.32], Lahore: [31.55, 74.34], Dhaka: [23.81, 90.41], Colombo: [6.93, 79.86], Thimphu: [27.47, 89.64], Mandalay: [21.97, 96.08] };
const ask = (id, lat, lon) => searchCategory(CATEGORIES.find((c) => c.id === id), { center: [lon, lat], ids: ['disha'] });
for (const [name, at] of Object.entries(INSIDE)) await ask('fuel', ...at).catch((e) => problems.push(`${name} is not answered: ${e.message}`));
for (const [name, at] of Object.entries(ABROAD)) await ask('fuel', ...at).then(() => problems.push(`${name} is answered from the files for India`), () => {});
const index = JSON.parse(fs.readFileSync(path.join(folder, 'index.json')));
const bits = Buffer.from(index.cover.bits, 'base64');
let squares = 0, answered = 0, found = 0;
for (let i = 0; i < index.cover.cols * index.cover.rows; i++) {
  if (!(bits[i >> 3] & (1 << (i & 7))) || squares++ % 40) continue; // one in 40
  const lon = index.cover.west + ((i % index.cover.cols) + 0.5) * index.cover.step, lat = index.cover.south + (Math.floor(i / index.cover.cols) + 0.5) * index.cover.step;
  const [west, south, east, north] = CONFIG.places.area; // open sea at the corners of the outline
  if (lon < west || lon > east || lat < south || lat > north) continue;
  answered++;
  try { if ((await ask('fuel', lat, lon)).places.length) found++; } catch (e) { problems.push(`${lat.toFixed(2)},${lon.toFixed(2)}: ${e.message}`); }
}
console.log(`${squares} squares in India; ${answered} tried, fuel found from ${Math.round((100 * found) / answered)}% of them`);

for (const [size, name, lat, lon] of SPOTS) {
  const row = { size, name, found: {} };
  for (const cat of CATEGORIES) {
    traffic = { files: 0, bytes: 0 };
    try {
      const { places, radius } = await searchCategory(cat, { center: [lon, lat], ids: ['disha'] });
      row.found[cat.id] = { n: places.length, km: radius / 1000, nearest: places[0] ? Math.round(places[0].distance) : null, first: places[0]?.name || '', files: traffic.files, kb: Math.round(traffic.bytes / 1024) };
      if (places.some((p, i) => i && p.distance < places[i - 1].distance) || places.some((p) => p.distance > radius)) problems.push(`${name}: ${cat.id} not in order`);
      if (!places.length && size === 'metro' && BASIC.includes(cat.id)) problems.push(`${name}: no ${cat.id}`);
    } catch (e) { row.found[cat.id] = { error: e.message }; problems.push(`${name}: ${cat.id}: ${e.message}`); }
  }
  rows.push(row);
  console.log(`${size.padEnd(6)}${name.padEnd(26)}${Object.entries(row.found).map(([id, f]) => `${id} ${f.error ? 'ERR' : `${f.n}@${f.km}`}`).join(', ')}`);
}

const live = [];
if (process.env.LIVE) {
  for (const i of [0, 2, 6, 7, 12, 16]) {
    const [, name, lat, lon] = SPOTS[i];
    for (const id of ['restaurants', 'fuel', 'atm']) {
      const cat = CATEGORIES.find((c) => c.id === id);
      const one = { name, id };
      for (const provider of ['disha', 'overpass', 'photon']) {
        const t = Date.now();
        try {
          const r = await searchCategory(cat, { center: [lon, lat], ids: [provider], signal: AbortSignal.timeout(90000) });
          one[provider] = `${r.places.length} within ${r.radius / 1000} km, nearest ${r.places[0] ? Math.round(r.places[0].distance) : '-'} m ${r.places[0]?.name || ''} (${Date.now() - t} ms)`;
        } catch (e) { one[provider] = `failed: ${e.message} (${Date.now() - t} ms)`; }
      }
      live.push(one);
      console.log(JSON.stringify(one));
    }
  }
}
if (process.argv[3]) fs.writeFileSync(process.argv[3], JSON.stringify({ problems, rows, live }, null, 1));
if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
console.log('All good');
