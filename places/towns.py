"""Every city, town, village and part of a town in India, with its district and state, for finding "SBI Ranchi" from far away.
Usage: towns.py <settlements.geojsonseq> <borders.geojsonseq> <out.tsv.gz>. Columns: kind, name, other names, lat, lon, district, state, people."""
import bisect, collections, gzip, json, math, sys
STEP = .005   # borders are followed in rows of about 500 m
NAMES = ('name:en', 'name', 'name:hi', 'alt_name', 'alt_name:en', 'old_name', 'old_name:en', 'official_name', 'short_name')
def lines(f):
    for l in open(f, encoding='utf-8'):
        if l.strip(' \x1e\n'): yield json.loads(l.strip(' \x1e\n'))
towns = []
for f in lines(sys.argv[1]):
    t = f['properties']; g = f['geometry']
    if g['type'] != 'Point': continue
    names = list(dict.fromkeys(x.strip() for k in NAMES for x in t.get(k, '').split(';') if x.strip() and '\t' not in x))
    if names: towns.append([t['place'], names, g['coordinates'][1], g['coordinates'][0], '', '', ''.join(c for c in t.get('population', '') if c.isdigit())[:9]])
rows = collections.defaultdict(list)
for i, t in enumerate(towns): rows[math.floor(t[2] / STEP)].append((t[3], i))
for r in rows.values(): r.sort()
count = collections.Counter()
for f in lines(sys.argv[2]):
    t = f['properties']; level = t.get('admin_level'); g = f['geometry']
    if g['type'] != 'MultiPolygon' or level not in ('4', '5'): continue
    if level == '4' and not t.get('ISO3166-2', 'IN-').startswith('IN-'): continue
    name = (t.get('name:en') or t.get('name') or '').replace(' District', '').replace(' district', '').strip(); at = 5 if level == '4' else 4; count[level] += 1
    cross = collections.defaultdict(list)
    for poly in g['coordinates']:
        for ring in poly:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                if y1 > y2: x1, y1, x2, y2 = x2, y2, x1, y1
                for k in range(math.ceil(y1 / STEP - .5), math.ceil(y2 / STEP - .5)):   # the rows whose middle this edge crosses
                    if k in rows: cross[k].append(x1 + ((k + .5) * STEP - y1) / (y2 - y1) * (x2 - x1))
    for k, xs in cross.items():
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for x, i in rows[k][bisect.bisect_left(rows[k], (a, -1)):bisect.bisect_right(rows[k], (b, len(towns)))]: towns[i][at] = name
kept = [t for t in towns if t[5]]
with gzip.open(sys.argv[3], 'wt', encoding='utf-8') as o:
    for k, n, la, lo, d, s, p in sorted(kept, key=lambda t: (t[5], t[4], t[1])): print(k, n[0], '|'.join(n[1:]), round(la, 4), round(lo, 4), d, s, p, sep='\t', file=o)
print('borders', dict(count), 'settlements', len(towns), 'in India', len(kept), 'without a district', sum(not t[4] for t in kept), collections.Counter(t[0] for t in kept).most_common())
assert len(kept) > 200000
