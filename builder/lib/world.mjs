// The streams of places outside India, for the app's "Live around the world" list, in one small file:
// they are spread over dozens of squares, which would be a lot to download for a list. The best known
// come first (`pick` in sources/youtube.json, 1 is the first), then the rest by name.

import { forTile } from './tiles.mjs';

export function buildWorld(records, status, entries) {
  const pick = new Map(entries.filter((e) => Number.isInteger(e.pick)).map((e) => [e.id, e.pick]));
  return records.filter((r) => r.src === 'youtube' && r.cc !== 'IN')
    .map((r) => ({ ...forTile(r, status[r.id]), ...(pick.has(r.id) ? { pick: pick.get(r.id) } : {}) }))
    .sort((a, b) => (a.pick || 1e6) - (b.pick || 1e6) || (a.name < b.name ? -1 : a.name > b.name ? 1 : a.id < b.id ? -1 : 1));
}
