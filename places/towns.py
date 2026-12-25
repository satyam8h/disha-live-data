"""Every city, town, village and part of a town in India, with its district and state, for finding "SBI Ranchi" from far away.
OpenStreetMap has few villages in Bihar or Uttar Pradesh. The Ministry of Rural Development's list of habitations (states/habitations.py) fills that.
Usage: towns.py <settlements.geojsonseq> <borders.geojsonseq> <out.tsv.gz>. Columns: kind, name, other names, lat, lon, district, state, people, block."""
import bisect, collections, glob, gzip, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../states')
from fold import keys
STEP = .005   # borders are followed in rows of about 500 m
NAMES = ('name:en', 'name', 'name:hi', 'alt_name', 'alt_name:en', 'old_name', 'old_name:en', 'official_name', 'short_name')
def lines(f):
    for l in open(f, encoding='utf-8'):
        if l.strip(' \x1e\n'): yield json.loads(l.strip(' \x1e\n'))
towns = []
for f in lines(sys.argv[1]):
    t = f['properties']; g = f['geometry']
    if 'place' not in t: continue
    if g['type'] == 'MultiPolygon':   # Bhubaneswar, for one, is only there as an area
        ring = max((p[0] for p in g['coordinates']), key=len); g = {'coordinates': [(min(x) + max(x)) / 2 for x in zip(*ring)]}
    elif g['type'] != 'Point': continue
    names = list(dict.fromkeys(' '.join(x.split()) for k in NAMES for x in t.get(k, '').split(';') if x.strip()))
    if names: towns.append([t['place'], names, g['coordinates'][1], g['coordinates'][0], '', '', ''.join(c for c in t.get('population', '') if c.isdigit())[:9], ''])
for l in gzip.open(HERE + '/../states/habitations.tsv.gz', 'rt', encoding='utf-8'):
    n, b, la, lo, p = l.rstrip('\n').split('\t'); towns.append(['habitation', [n], float(la), float(lo), '', '', p, b])
rows = collections.defaultdict(list)
for i, t in enumerate(towns): rows[math.floor(t[2] / STEP)].append((t[3], i))
for r in rows.values(): r.sort()
count = collections.Counter()
def borders():
    for f in lines(sys.argv[2]):
        t = f['properties']; level = t.get('admin_level'); g = f['geometry']
        if g['type'] != 'MultiPolygon' or level not in ('4', '5') or (level == '4' and not t.get('ISO3166-2', 'IN-').startswith('IN-')): continue
        count[level] += 1; yield (t.get('name:en') or t.get('name') or '').replace(' District', '').replace(' district', '').strip(), 5 if level == '4' else 4, g['coordinates']
    # a state whose border is not whole in that file (Arunachal Pradesh): our own outline, for what has no state yet
    for f in sorted(glob.glob(HERE + '/../states/*.outline.txt')):
        g = json.load(open(f)); yield f.split('/')[-1].split('.')[0].replace('_', ' ').title().replace(' And ', ' and '), 0, [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
for name, at, polys in borders():
    cross = collections.defaultdict(list)
    for poly in polys:
        for ring in poly:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                if y1 > y2: x1, y1, x2, y2 = x2, y2, x1, y1
                for k in range(math.ceil(y1 / STEP - .5), math.ceil(y2 / STEP - .5)):   # the rows whose middle this edge crosses
                    if k in rows: cross[k].append(x1 + ((k + .5) * STEP - y1) / (y2 - y1) * (x2 - x1))
    for k, xs in cross.items():
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for x, i in rows[k][bisect.bisect_left(rows[k], (a, -1)):bisect.bisect_right(rows[k], (b, len(towns)))]:
                if at: towns[i][at] = name
                elif not towns[i][5]: towns[i][5] = name; count['by our outline: ' + name] += 1
kept = [t for t in towns if t[5]]
# one that is in both lists, or twice in one, is there once: the same name within 3 km
far = lambda a, b: math.hypot(a[2] - b[2], (a[3] - b[3]) * math.cos(math.radians(a[2]))) * 111.2
cells = collections.defaultdict(list); one = []; apart = collections.Counter(); order = {k: i for i, k in enumerate(('city', 'town', 'municipality', 'suburb', 'village', 'quarter', 'neighbourhood', 'hamlet', 'locality', 'habitation'))}
for t in sorted(kept, key=lambda t: (order.get(t[0], 9), -int(t[6] or 0))):
    K = {k for n in t[1] for k in [' '.join(keys(n))] if k}; x, y = math.floor(t[2] / .1), math.floor(t[3] / .1)
    twins = [(far(t, o), o) for i in range(-1, 2) for j in range(-1, 2) for k in K for o in cells[x + i, y + j, k]]
    d, o = min(twins, key=lambda a: a[0], default=(99, None))
    if t[0] == 'habitation' and o and o[0] != 'habitation': apart['under 1 km' if d < 1 else '1 to 2 km' if d < 2 else '2 to 3 km' if d < 3 else '3 to 6 km'] += 1
    if d < (12 if o and 'city' in (o[0], t[0]) else 6 if o and 'town' in (o[0], t[0]) and t[0] != 'habitation' else 3):
        o[1] += [n for n in t[1] if n not in o[1]] if t[0] != 'habitation' else []
        o[6] = o[6] or t[6]; o[7] = o[7] or t[7]; continue
    one.append(t)
    for k in K: cells[x, y, k].append(t)
print('habitations near a settlement of the same name:', dict(apart), '| together', len(kept), '->', len(one)); kept = one
with gzip.open(sys.argv[3], 'wt', encoding='utf-8') as o:
    for k, n, la, lo, d, s, p, b in sorted(kept, key=lambda t: (t[5], t[4], t[1])): print(k, n[0], '|'.join(n[1:]), round(la, 4), round(lo, 4), d, s, p, b, sep='\t', file=o)
print(collections.Counter(t[5] for t in kept).most_common()); print('borders', dict(count), 'settlements', len(towns), 'in India', len(kept), 'without a district', sum(not t[4] for t in kept), collections.Counter(t[0] for t in kept).most_common())
assert len(kept) > 900000
