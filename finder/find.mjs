// Looks for live cameras in India on YouTube: roads, streets, markets, stations, beaches.
//
//   YOUTUBE_API_KEY=... node finder/find.mjs
//
// It only makes a list to look through (report/found.md and found.json). Nothing goes into the
// catalogue by itself: a person opens each stream and checks that it is really live, that it shows
// a public place, and that it is streamed by the camera's owner. See "Adding an official stream" in
// the README. "no" in finder/reviewed.json keeps a rejected channel off the list for good.
//
// Quota: SEARCHES_PER_RUN searches out of YouTube's 100 a day, which other apps on the same key share.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { request } from '../builder/lib/net.mjs';
import { readList } from '../builder/adapters/youtube.mjs';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const API = 'https://www.googleapis.com/youtube/v3/';
export const SEARCHES_PER_RUN = 8;
const FORGET_MS = 45 * 24 * 3600 * 1000;

export const QUERIES = [
  'live road traffic camera india', 'live street camera india', 'live cctv road view india', 'live highway camera india',
  'live market street view india', 'live traffic signal camera india', 'live railway station camera india', 'live railway crossing camera india',
  'live beach camera india', 'live camera kerala road', 'live camera tamil nadu road', 'live camera karnataka road',
  'live camera mumbai street', 'live camera delhi street', 'live camera kolkata street', 'live camera bangalore traffic',
  'live camera hyderabad traffic', 'live camera pune road', 'live camera gujarat road', 'live camera rajasthan street',
  'live camera uttar pradesh road', 'live camera bihar road', 'live camera punjab road', 'live camera himachal mountain',
  'live camera uttarakhand mountain', 'live camera kashmir', 'live camera goa beach', 'live camera ganga ghat',
  'live camera assam road', 'live bird feeder camera india', 'सड़क लाइव कैमरा', 'बाजार लाइव कैमरा',
];

/** The searches of one run: the list is walked through, so each comes up about once a day. */
export function queriesFor(now, n = SEARCHES_PER_RUN) {
  const run = Math.floor(now / (6 * 3600 * 1000));
  return Array.from({ length: n }, (_, i) => QUERIES[(run * n + i) % QUERIES.length]);
}

const CAMERA = /\b(cam|camera|cctv|webcam|street ?view|road ?view|traffic|24 ?[x*×/] ?7|railcam)\b|कैमरा|सड़क/i;
const PLACE = /\b(road|street|highway|junction|circle|chowk|market|bazaa?r|bridge|flyover|toll|station|railway|crossing|beach|ghat|river|lake|hill|mountain|city|town|village|signal|nagar)\b|बाजार|सड़क/i;
const NOT_CAMERA = /\b(news|breaking|election|cricket|match|score|gaming|gameplay|bgmi|free ?fire|gta|minecraft|simulator|roblox|song|songs|music|lofi|bhajan|kirtan|aarti|darshan|movie|serial|episode|trading|nifty|astrology|podcast|class|lecture|drive|driving|ride|riding|vlog|walk|walking|tour|journey|archive)\b/i;
const FOREIGN = /\b(singapore|usa|uk|london|japan|tokyo|thailand|vietnam|bangladesh|dhaka|pakistan|karachi|lahore|nepal|kathmandu|sri lanka|indonesia|bali|russia|ukraine|korea|times square|new york|indiana|indianapolis)\b/i;

// Proof that a stream is about India: a place named in it, or a channel registered in India.
const INDIA = /\b(india|bharat|kerala|tamil ?nadu|karnataka|andhra|telangana|maharashtra|gujarat|rajasthan|punjab|haryana|uttar pradesh|uttarakhand|himachal|bihar|jharkhand|west bengal|odisha|assam|meghalaya|manipur|nagaland|mizoram|tripura|sikkim|arunachal|chhattisgarh|madhya pradesh|goa|kashmir|ladakh|mumbai|delhi|noida|gurgaon|gurugram|kolkata|chennai|bangalore|bengaluru|hyderabad|pune|ahmedabad|surat|jaipur|lucknow|kanpur|nagpur|indore|bhopal|patna|vadodara|rajkot|varanasi|agra|amritsar|ludhiana|chandigarh|mohali|shimla|manali|dehradun|rishikesh|haridwar|mussoorie|nainital|srinagar|jammu|leh|coimbatore|madurai|trichy|salem tamil|tirupp?ur|ooty|kochi|cochin|ernakulam|trivandrum|thiruvananthapuram|kozhikode|calicut|kannur|thrissur|palakkad|kollam|kottayam|munnar|wayanad|mangalore|mangaluru|udupi|mysore|mysuru|hubli|belgaum|vizag|visakhapatnam|vijayawada|tirupati|warangal|guwahati|shillong|siliguri|darjeeling|howrah|durgapur|ranchi|jamshedpur|raipur|bhubaneswar|cuttack|puri|udaipur|jodhpur|ajmer|kota|nashik|aurangabad|kolhapur|solapur|thane|lonavala|mahabaleshwar)\b|[\u0900-\u0D7F]{3}/i;
export const inIndia = (v, country) => INDIA.test(`${v.snippet.title} ${v.snippet.channelTitle} ${v.snippet.description || ''}`) || country === 'IN';

/** How likely it is a fixed camera in India. Only decides the order, and what is left out. */
export function score(v) {
  const title = v.snippet.title || '', text = `${title} ${v.snippet.description || ''}`;
  let s = 0;
  if (CAMERA.test(title)) s += 3; else if (CAMERA.test(text)) s += 1;
  if (PLACE.test(title)) s += 2; else if (PLACE.test(text)) s += 1;
  if (NOT_CAMERA.test(title)) s -= 5;
  if (FOREIGN.test(text)) s -= 5;
  if (['10', '20', '25'].includes(v.snippet.categoryId)) s -= 2; // music, gaming, news
  const hours = (v.now - Date.parse(v.liveStreamingDetails?.actualStartTime || '')) / 3600000;
  if (v.liveStreamingDetails?.actualEndTime) { /* not on now: its age says nothing */ } else if (hours > 24) s += 2; else if (hours > 6) s += 1;
  return s;
}

/** Asks Google, and on a refusal says why in Google's own words, with the key taken out. */
export async function askGoogle(url, { headers }) {
  const r = await request(url, { timeout: 30000, headers: { accept: 'application/json', ...headers } });
  try {
    const j = await r.res.json().catch(() => ({}));
    if (r.res.ok) return j;
    const e = j.error || {};
    const why = [e.details?.find((d) => d.reason)?.reason || e.errors?.[0]?.reason, e.message].filter(Boolean).join(': ');
    throw Object.assign(new Error(`HTTP ${r.res.status} ${why.split(headers['x-goog-api-key']).join('[key]')}`.trim()), { status: r.res.status });
  } finally { r.done(); }
}

/** What is wrong with a pasted key, without giving any of it away. */
export function keyShape(key) {
  if (/^AIza[\w-]{35}$/.test(key)) return 'has the shape of a Google API key';
  if (/AIza[\w-]{35}/.test(key)) return 'has a Google API key in it, with something extra around it';
  if (/^AIza/.test(key)) return `starts like a Google API key, but is too ${key.length < 39 ? 'short' : 'long'} or has odd characters`;
  if (/[•*…]{3}/.test(key)) return 'is the hidden dots, not the key';
  if (/apps\.googleusercontent\.com/.test(key)) return 'is a client ID, not an API key';
  if (/^GOCSPX-/.test(key)) return 'is a client secret, not an API key';
  if (/^https?:/.test(key)) return 'is a web address';
  if (/^[0-9a-f]{8}-[0-9a-f-]{27}$/i.test(key)) return 'is the ID of a key, not the key';
  if (/^api key/i.test(key)) return 'is the name of the key, not the key';
  if (/^YOUTUBE_API_KEY/i.test(key)) return 'is the name of the secret, not the key';
  if (/^AQ\./.test(key)) return 'is one of Google’s newer keys (not the AIza kind)';
  if (/^(gh[pousr]_|github_pat_)/.test(key)) return 'is a GitHub token, not a Google key';
  return `is something else: ${key.length < 20 ? 'short' : key.length > 60 ? 'long' : 'about as long as a key'}${/\s/.test(key) ? ', with spaces' : ''}`;
}

const readJSON = (f, fallback) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { if (e.code === 'ENOENT') return fallback; throw e; } };
const clean = (s, max) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, max);

/**
 * What to search: live streams on one day, and on the next the ones that ended in the last 10 days,
 * because many cameras in India stream only for some hours. ALL=1 (by hand) does a large round.
 */
export function planFor(now, all = false) {
  if (all) return [...QUERIES.map((q) => ({ q, ended: true })), ...QUERIES.slice(0, 12).map((q) => ({ q, ended: false }))];
  const ended = Math.floor(now / (24 * 3600 * 1000)) % 2 === 1;
  return queriesFor(now).map((q) => ({ q, ended }));
}

export async function find({ key, now = Date.now(), get = askGoogle, seen = [], listed = [], rejected = [], plan = planFor(now), log = console.log }) {
  // the key goes in a header, so it is never part of an address that could end up in a log
  const ask = (method, params) => get(`${API}${method}?${new URLSearchParams(params)}`, { headers: { 'x-goog-api-key': key } });
  const skip = new Set([...listed, ...rejected]);
  const ids = new Set();
  let failed = 0;
  for (const { q, ended } of plan) {
    try {
      const j = await ask('search', { part: 'snippet', type: 'video', ...(ended ? { eventType: 'completed', order: 'date', publishedAfter: new Date(now - 10 * 24 * 3600 * 1000).toISOString() } : { eventType: 'live' }), videoEmbeddable: 'true', regionCode: 'IN', maxResults: '50', q });
      for (const it of j.items || []) if (it.id?.videoId && !skip.has(it.snippet?.channelId)) ids.add(it.id.videoId);
    } catch (e) {
      failed++;
      log(`search "${q}": ${e.message}`);
      if ([400, 401, 403, 429].includes(e.status)) break; // the key or the day's limit: more searches will not help
    }
  }
  if (failed && !ids.size) throw new Error('no search worked: is the key right, and is there quota left today?');

  const out = new Map(seen.filter((c) => c.india && !skip.has(c.channel) && now - Date.parse(c.last) < FORGET_MS).map((c) => [c.channel, c]));
  const all = [...ids];
  let fresh = 0;
  for (let i = 0; i < all.length; i += 50) {
    const j = await ask('videos', { part: 'snippet,status,liveStreamingDetails', id: all.slice(i, i + 50).join(',') });
    const chans = [...new Set((j.items || []).map((v) => v.snippet?.channelId).filter(Boolean))];
    const country = new Map();
    if (chans.length) for (const c of (await ask('channels', { part: 'snippet', id: chans.join(','), maxResults: '50' })).items || []) country.set(c.id, c.snippet?.country || '');
    for (const v of j.items || []) {
      const live = v.snippet?.liveBroadcastContent === 'live', end = v.liveStreamingDetails?.actualEndTime || '';
      if ((!live && !end) || !inIndia(v, country.get(v.snippet.channelId)) || v.status?.embeddable === false || skip.has(v.snippet.channelId)) continue;
      const points = score({ ...v, now });
      if (points < 4) continue;
      const old = out.get(v.snippet.channelId);
      const at = new Date(now).toISOString();
      if (old && old.last === at && old.score >= points) continue; // two streams of one channel: the likelier one
      if (!old) fresh++;
      out.set(v.snippet.channelId, {
        channel: v.snippet.channelId, name: clean(v.snippet.channelTitle, 80),
        title: clean(v.snippet.title, 120), video: v.id, about: clean(v.snippet.description, 240),
        live, ended: end, india: true, country: country.get(v.snippet.channelId) || '',
        started: v.liveStreamingDetails?.actualStartTime || '', score: points,
        first: old?.first || at, last: at, times: (old?.times || 0) + (old?.last === at ? 0 : 1),
      });
    }
  }
  const found = [...out.values()].sort((a, b) => b.score - a.score || b.times - a.times || (a.channel < b.channel ? -1 : 1));
  return { found, fresh, looked: all.length, failed };
}

const cell = (s) => String(s).replace(/[|\\[\]<>`*_]/g, ' ').replace(/@/g, '(at)');
export function markdown(found, at) {
  const rows = found.map((c) => `| ${c.score} | [${cell(c.title)}](https://www.youtube.com/watch?v=${c.video}) | [${cell(c.name)}](https://www.youtube.com/channel/${c.channel}) | ${c.live ? 'live' : `ended ${String(c.ended).slice(0, 10)}`} | ${c.times} | ${c.last.slice(0, 16).replace('T', ' ')} |`);
  return `# Live cameras in India that the finder came across

Nothing here is in Disha yet: each one must be opened and checked first (really live, a public place, streamed by the camera's owner). Last run: ${at.slice(0, 16).replace('T', ' ')} UTC.

| Points | Stream | Channel | On air | Times seen | Last seen (UTC) |
|---|---|---|---|---|---|
${rows.join('\n')}
`;
}

if (process.argv[1] && import.meta.url === `file://${process.argv[1]}`) {
  const key = (process.env.YOUTUBE_API_KEY || '').trim();
  if (key) console.log(`the key: ${keyShape(key)}`);
  if (!key) { console.log('No YOUTUBE_API_KEY secret yet: nothing searched. See the README, "The finder".'); process.exit(0); }
  const F = path.join(ROOT, 'report', 'found.json');
  const now = Date.now();
  const r = await find({
    key, now, plan: planFor(now, process.env.ALL === 'true'),
    seen: readJSON(F, { found: [] }).found,
    listed: readList().map((e) => e.channel),
    rejected: readJSON(path.join(ROOT, 'finder', 'reviewed.json'), { no: [] }).no.map((e) => e.channel),
  });
  const at = new Date(now).toISOString();
  fs.mkdirSync(path.dirname(F), { recursive: true });
  fs.writeFileSync(F, `${JSON.stringify({ at, found: r.found }, null, 2)}\n`);
  fs.writeFileSync(path.join(ROOT, 'report', 'found.md'), markdown(r.found, at));
  console.log(`${r.looked} streams looked at, ${r.fresh} new on the list, ${r.found.length} in all`);
}
