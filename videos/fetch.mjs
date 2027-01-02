// Reads the full list of videos of each official tourism channel in channels.json.
//
//   YOUTUBE_API_KEY=... node videos/fetch.mjs out.json
//
// It uses none of YouTube's 100 searches a day: a channel's list costs 1 of 10,000 units for every 50 videos, and
// so do the lengths. Only what may be shown in other apps is kept, and nothing that is marked as made for children,
// because for those YouTube asks for rules of their own. YouTube lets an app keep this for 30 days at most, so the
// list is read again every week and never merged with an older one.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { askGoogle } from '../finder/find.mjs';

const API = 'https://www.googleapis.com/youtube/v3/';
const seconds = (iso) => { const m = /^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$/.exec(iso || ''); return m ? (+m[1] || 0) * 86400 + (+m[2] || 0) * 3600 + (+m[3] || 0) * 60 + (+m[4] || 0) : 0; };

export async function readChannel(channel, { key, get = askGoogle }) {
  const ask = (method, params) => get(`${API}${method}?${new URLSearchParams(params)}`, { headers: { 'x-goog-api-key': key } });
  const ids = [];
  let page = '';
  do {
    const j = await ask('playlistItems', { part: 'contentDetails', playlistId: `UU${channel.c.slice(2)}`, maxResults: '50', ...(page ? { pageToken: page } : {}) });
    ids.push(...(j.items || []).map((x) => x.contentDetails.videoId));
    page = j.nextPageToken || '';
  } while (page && ids.length < 20000);
  const out = [];
  for (let i = 0; i < ids.length; i += 50) {
    const j = await ask('videos', { part: 'snippet,contentDetails,status', id: ids.slice(i, i + 50).join(',') });
    for (const v of j.items || []) {
      if (!v.status?.embeddable || v.status.privacyStatus !== 'public' || v.status.madeForKids || (v.snippet.liveBroadcastContent || 'none') !== 'none') continue;
      const blocked = v.contentDetails.regionRestriction;
      if (blocked?.blocked?.includes('IN') || (blocked?.allowed && !blocked.allowed.includes('IN')) || v.contentDetails.contentRating?.ytRating) continue;
      out.push({ v: v.id, c: channel.c, t: v.snippet.title.replace(/\s+/g, ' ').trim(), d: (v.snippet.description || '').replace(/\s+/g, ' ').slice(0, 400), s: seconds(v.contentDetails.duration), y: v.snippet.publishedAt.slice(0, 10) });
    }
  }
  return { all: ids.length, videos: out };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const key = (process.env.YOUTUBE_API_KEY || '').trim();
  if (!key) { console.log('No YOUTUBE_API_KEY: nothing to do'); process.exit(1); }
  const list = JSON.parse(fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'channels.json'), 'utf8')), videos = [];
  for (const c of list) { const r = await readChannel(c, { key }); console.log(`${c.name}: ${r.all} videos, ${r.videos.length} may be shown`); videos.push(...r.videos); }
  fs.writeFileSync(process.argv[2], `${JSON.stringify({ at: new Date().toISOString(), videos }).replace(/\},\{/g, '},\n{')}\n`);
}
