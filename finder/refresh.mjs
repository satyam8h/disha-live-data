// Keeps the addresses of the fixed streams in sources/youtube.json right. A YouTube stream that stops
// and starts again gets a new address, so a list of addresses slowly goes dead. For every entry with
// `match`, this asks YouTube whether its video is still live. If not, it looks through the newest
// streams of the same channel for a live one whose title has all the words in `match`, and writes
// its address down. It never adds an entry, never changes the channel, and keeps the old address when
// it finds nothing (the app hides a stream that is not live).
//
// Run every hour by .github/workflows/streams.yml. Needs YOUTUBE_API_KEY. Cost: about 2 units a run,
// and 2 more for each channel with a dead stream, out of the 10,000 free units a day.

import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const API = 'https://www.googleapis.com/youtube/v3/';
const FILE = fileURLToPath(new URL('../sources/youtube.json', import.meta.url));

export const fits = (title, words) => { const t = String(title || '').toLowerCase(); return words.every((w) => t.includes(w.toLowerCase())); };
export const isLive = (v) => v?.snippet?.liveBroadcastContent === 'live' && !!v.liveStreamingDetails?.actualStartTime && !v.liveStreamingDetails.actualEndTime;

async function videos(ids, ask) {
  const out = new Map();
  for (let i = 0; i < ids.length; i += 50) {
    const j = await ask('videos', { part: 'snippet,status,liveStreamingDetails', id: ids.slice(i, i + 50).join(','), maxResults: 50 });
    for (const v of j?.items || []) out.set(v.id, v);
  }
  return out;
}

/** What to change: [{ id, from, to, title }], and the streams that are off with no new address. */
export async function refresh(streams, ask) {
  const fixed = streams.filter((s) => s.video && s.match?.length);
  const now = await videos([...new Set(fixed.map((s) => s.video))], ask);
  const good = (v, s) => isLive(v) && v.snippet.channelId === s.channel && v.status?.embeddable !== false && fits(v.snippet.title, s.match);
  const dead = fixed.filter((s) => !good(now.get(s.video), s));
  const changes = [], off = [], lists = new Map();
  for (const s of dead) {
    if (!lists.has(s.channel)) {
      const j = await ask('playlistItems', { part: 'contentDetails', playlistId: `UULV${s.channel.slice(2)}`, maxResults: 50 });
      const ids = (j?.items || []).map((i) => i.contentDetails.videoId);
      lists.set(s.channel, ids.length ? [...(await videos(ids, ask)).values()] : []);
    }
    const found = lists.get(s.channel).filter((v) => good(v, s))
      .sort((a, b) => Date.parse(b.liveStreamingDetails.actualStartTime) - Date.parse(a.liveStreamingDetails.actualStartTime))[0];
    if (found) changes.push({ id: s.id, from: s.video, to: found.id, title: found.snippet.title }); else off.push(s.id);
  }
  return { checked: fixed.length, changes, off };
}

/** Put the new addresses in the file's text, leaving everything else as it was. */
export function apply(text, changes) {
  let out = text;
  for (const c of changes) {
    const at = out.indexOf(`"id": "${c.id}"`);
    const v = at < 0 ? -1 : out.indexOf(`"video": "${c.from}"`, at);
    const next = at < 0 ? -1 : out.indexOf('"id": "', at + 6);
    if (v < 0 || (next > 0 && v > next) || !/^[\w-]{11}$/.test(c.to)) throw new Error(`cannot place the new address of ${c.id}`);
    out = out.slice(0, v) + `"video": "${c.to}"` + out.slice(v + `"video": "${c.from}"`.length);
  }
  JSON.parse(out);
  return out;
}

async function main() {
  const key = (process.env.YOUTUBE_API_KEY || '').trim();
  if (!key) { console.log('no YOUTUBE_API_KEY: nothing to do'); return; }
  const ask = async (what, params) => {
    const res = await fetch(`${API}${what}?${new URLSearchParams(params)}`, { headers: { 'X-goog-api-key': key }, signal: AbortSignal.timeout(20000) });
    if (res.status === 404) return null;
    if (!res.ok) throw new Error(`YouTube answered HTTP ${res.status} to ${what}`);
    return res.json();
  };
  const text = fs.readFileSync(FILE, 'utf8');
  const r = await refresh(JSON.parse(text).streams, ask);
  console.log(`${r.checked} streams checked, ${r.changes.length} new addresses, ${r.off.length} off`);
  for (const c of r.changes) console.log(`  ${c.id}: ${c.from} -> ${c.to} (${c.title})`);
  if (r.off.length) console.log(`  off: ${r.off.join(', ')}`);
  if (r.changes.length) fs.writeFileSync(FILE, apply(text, r.changes));
}

if (import.meta.url === `file://${process.argv[1]}`) main().catch((e) => { console.error(e.message); process.exit(1); });
