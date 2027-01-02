// Run by hand: looks up channels by their @names, to choose and check the official ones for channels.json.
//   YOUTUBE_API_KEY=... node videos/who.mjs out.json   (1 unit for each name)
import fs from 'node:fs';
import { askGoogle } from '../finder/find.mjs';
const key = (process.env.YOUTUBE_API_KEY || '').trim(), out = [];
const ask = (m, p) => askGoogle(`https://www.googleapis.com/youtube/v3/${m}?${new URLSearchParams(p)}`, { headers: { 'x-goog-api-key': key } });
const told = (x, by) => ({ by, c: x.id, name: x.snippet.title, at: x.snippet.customUrl, land: x.snippet.country || '', since: x.snippet.publishedAt.slice(0, 4), videos: +x.statistics.videoCount, subs: +x.statistics.subscriberCount, d: x.snippet.description.replace(/\s+/g, ' ').slice(0, 260) });
const { handles, searches } = JSON.parse(fs.readFileSync(new URL('./who.json', import.meta.url), 'utf8'));
for (const h of handles) { try { const j = await ask('channels', { part: 'snippet,statistics', forHandle: h }); for (const x of j.items || []) out.push(told(x, `@${h}`)); } catch (e) { console.log(h, e.message); } }
for (const q of searches) { try { const s = await ask('search', { part: 'snippet', type: 'channel', maxResults: '6', regionCode: 'IN', q }); const ids = (s.items || []).map((x) => x.id.channelId); if (ids.length) for (const x of (await ask('channels', { part: 'snippet,statistics', id: ids.join(',') })).items || []) out.push(told(x, q)); } catch (e) { console.log(q, e.message); } }
fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
