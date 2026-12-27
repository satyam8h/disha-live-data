// What enough people agree on, from the answers to "Is this place here?" in the Disha app. The server that collects them
// (tools/answers/worker.js of github.com/satyam8h/disha-maps) only counts; the judging is done here, every 3 hours.
//
// Counted are networks, not phones, so that one person with one connection is one voice:
//   gone   3 say so, over at least 20 hours, and twice as many as say otherwise. It is hidden for everyone
//   moved  2 marked spots within 100 m of each other, more than say otherwise. It is shown in the middle of those
//   here   2 more say yes than anything else
//   doubt  2 say it is gone, and more than say otherwise. The card says so, nothing is hidden

export const PARTS = [...[...'0123456789abcdef'].map((c) => `o${c}`), ...[...'abcdefghijklmnopqrstuvwxyz'].map((c) => `g${c}`)];
const PLACE = /^(o[0-9a-f]{32}|g[a-z]{1,2}\d{1,8})$/, HOUR = 3600 * 1000, FARTHEST = 10000, TOGETHER = 100;

export function metres([a, b], [c, d]) {
  const rad = Math.PI / 180, s = Math.sin(((c - a) * rad) / 2) ** 2 + Math.cos(a * rad) * Math.cos(c * rad) * Math.sin(((d - b) * rad) / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(s));
}
const round = (x) => Math.round(x * 1e5) / 1e5;
const middle = (list) => { const l = [...list].sort((a, b) => a - b); return round((l[(l.length - 1) >> 1] + l[l.length >> 1]) / 2); };

/** @param tallies what the server gives for each part  @param ignore ids that people's answers don't change */
export function judge(tallies, ignore = new Set()) {
  const by = new Map(), marks = new Map(), out = { gone: [], doubt: [], here: [], moved: {} };
  for (const t of tallies) {
    if (t?.v !== 1 || !Array.isArray(t.votes) || !Array.isArray(t.spots)) throw new Error('not a tally');
    for (const [place, say, n, first, last] of t.votes) if (PLACE.test(place) && !ignore.has(place) && Number.isInteger(n)) by.set(place, { ...by.get(place), [say]: { n, first, last } });
    for (const [place, network, lat, lon, flat, flon] of t.spots) {
      if (![lat, lon, flat, flon].every(Number.isFinite) || metres([lat, lon], [flat, flon]) > FARTHEST) continue;
      if (!marks.has(place)) marks.set(place, new Map());
      if (!marks.get(place).has(network)) marks.get(place).set(network, [lat, lon, flat, flon]); // (the newest of a network comes first)
    }
  }
  for (const [place, v] of [...by].sort(([a], [b]) => (a < b ? -1 : 1))) {
    const yes = v.yes?.n || 0, no = v.no?.n || 0, moved = v.moved?.n || 0, spots = [...(marks.get(place)?.values() || [])].slice(0, 200);
    let near = [];
    for (const s of spots) { const l = spots.filter((x) => metres(s, x) <= TOGETHER); if (l.length > near.length) near = l; }
    if (no >= 3 && no >= 2 * (yes + moved) && v.no.last - v.no.first >= 20 * HOUR) out.gone.push(place);
    else if (near.length >= 2 && near.length > yes + no) out.moved[place] = [middle(near.map((s) => s[0])), middle(near.map((s) => s[1])), near[0][2], near[0][3]];
    else if (yes >= 2 + no + moved) out.here.push(place);
    else if (no >= 2 && no > yes + moved) out.doubt.push(place);
  }
  return out;
}

/** Somebody may be playing with it: far more places gone or moved at once than people could have looked at. Then the last file stays. */
export function strange(now, before) {
  const n = (x) => (x ? x.gone.length + Object.keys(x.moved).length : 0);
  return n(now) > n(before) + Math.max(200, n(before) * 0.5);
}
