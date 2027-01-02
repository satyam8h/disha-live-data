#!/usr/bin/env python3
"""Makes places/<state>.csv.gz, the places that match.py looks for in the titles of videos.

  python3 videos/gazetteer.py <folder> [state ...]   (run by hand, not every week)

The folder holds <state>.dist.json, .osm.json, .wor.json and .pl.json from OpenStreetMap (ODbL; districts, sights, places of
worship, towns and villages) and wd.json from Wikidata (CC0; every sight of India). The lists in states/ are added to them."""
import csv, gzip, io, json, os, re, sys, collections
from shapely.geometry import Point, LineString
from shapely.ops import polygonize, unary_union
from shapely.prepared import prep
here = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[1]; dest = os.path.join(here, 'places')
load = lambda f: json.load(open(os.path.join(src, f))) if os.path.exists(os.path.join(src, f)) else []
LANGS = 'en hi bn mr gu kn ta te or pa as ml'.split()
NAMES = ['alt_name', 'alt_name:en', 'official_name', 'official_name:en', 'old_name', 'loc_name', 'int_name', 'short_name', *(f'name:{l}' for l in LANGS[1:])]
SKIP = re.compile(r'^(hotel|guest_house|hostel|motel|apartment|information|artwork|picnic_site|camp_site|wayside_\w+|boundary_stone|milestone|stream|canal|drain|river|ditch|hamlet|isolated_dwelling|pitch|playground|sports_centre|fitness\w*|swimming_pool|tree|cliff|scrub|wood|grassland|sand|coastline)$')
def kind_of(t):
    for k in ('tourism', 'historic', 'natural', 'waterway', 'leisure', 'boundary', 'amenity', 'man_made', 'place', 'building'):
        if k in t and t[k] not in ('yes', 'no'):
            if t[k] == 'place_of_worship': return {'hindu': 'temple', 'jain': 'temple', 'christian': 'church', 'muslim': 'mosque', 'sikh': 'gurudwara', 'buddhist': 'monastery'}.get(t.get('religion'), 'temple')
            return t[k]
    return 'pass' if t.get('mountain_pass') == 'yes' else 'place'
SIGHT = re.compile(r'attraction|temple|worship|museum|park|historic|monument|waterfall|beach|lake|view|zoo|mosque|church|gurud|dam\b|nature|garden|fort|palace|cave|planet|island|peak|monaster|shrine', re.I)
TRADE = re.compile(r'hotel|store|shop|school|bank|clinic|resort|hospital|travels|studio|restaurant|caf|hall|coll|atm|lodge', re.I)
WATER = re.compile(r'lake|falls|dam\b|backwater|reservoir|sagar|sarovar|talab|talao|\btal\b|\btaal\b|jheel|jhil|beel|kund|cheruvu|kere\b|eri\b|kayal|\btso\b|pat\b|झील|सागर|तालाब|सरोवर|कुंड', re.I)
WD = load('wd.json')
os.makedirs(dest, exist_ok=True); total = 0
for st in sys.argv[2:] or sorted(f[:-10] for f in os.listdir(src) if f.endswith('.dist.json')):
    out, D = [], []
    for r in load(f'{st}.dist.json'):
        lines = [LineString([(p['lon'], p['lat']) for p in m['geometry']]) for m in r.get('members', []) if m['type'] == 'way' and len(m.get('geometry', [])) > 1 and m.get('role') != 'inner']
        poly = unary_union(list(polygonize(unary_union(lines)))) if lines else None; t = r['tags']
        if poly is None or poly.is_empty: print(st, 'no outline for', t.get('name')); continue
        name = re.sub(r'\s+District$', '', t.get('name:en') or t['name'])
        D.append((name, prep(poly), poly.bounds)); c = poly.representative_point()
        out.append(['district', name, '|'.join(dict.fromkeys(filter(None, [name, t.get('name'), *(t.get(k) for k in NAMES)]))), round(c.y, 5), round(c.x, 5), name])
    def where(la, lo):
        p = Point(lo, la); return next((n for n, q, b in D if b[0] <= lo <= b[2] and b[1] <= la <= b[3] and q.contains(p)), '')
    def add(kind, names, la, lo):
        names = list(dict.fromkeys(n.replace('|', ' ').replace('\n', ' ').strip() for s in names if s for n in s.split(';') if n.strip()))
        if not names or SKIP.match(kind) or kind in ('water', 'wetland', 'bay') and not WATER.search(' '.join(names)): return
        d = where(la, lo)
        if d: out.append([kind, names[0], '|'.join(names[:12]), round(la, 5), round(lo, 5), d])
    for f in ('osm', 'wor', 'pl'):
        for e in load(f'{st}.{f}.json'):
            t, c = e['tags'], e.get('center', e)
            if 'lat' in c: add(kind_of(t), [t.get('name:en'), t['name'], *(t[k] for k in NAMES if k in t)], c['lat'], c['lon'])
    box = [min(b[0] for *_, b in D), min(b[1] for *_, b in D), max(b[2] for *_, b in D), max(b[3] for *_, b in D)]
    for r in (WD.values() if WD else []):
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['c'])
        if m and r.get('n') and box[0] <= float(m[1]) <= box[2] and box[1] <= float(m[2]) <= box[3]: add(r['k'][-1], r['n'], float(m[2]), float(m[1]))
    for r in load(f'{st}.wd.json'):   # villages too, where that list was fetched
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['c']['value']); k = r.get('kinds', {}).get('value', '')
        if m and re.search(r'village|human settlement|census town|gram panchayat|\b(city|town|municipality)', k) and not re.search(r'block of|tehsil|taluk|railway|school|college', k): add('town' if re.search(r'\b(city|town|municipality)', k) else 'village', r['names']['value'].split('|'), float(m[2]), float(m[1]))
    f = os.path.join(here, '..', 'states', f'{st}.csv.gz')
    for r in csv.DictReader(io.TextIOWrapper(gzip.open(f), encoding='utf8')) if os.path.exists(f) else []:
        if r['kind'] in ('food', 'shop', 'stay', 'service', 'medical', 'edu') or r['trust'] == 'low' or r['spot'] not in ('exact', 'survey'): continue
        if SIGHT.search(r['kind'] + ' ' + ('' if TRADE.search(r['name']) else r['name'])): add(r['kind'], [r['name'], r['hindi']], float(r['lat']), float(r['lon']))
    near = collections.defaultdict(list)
    for x in out:
        for i in (-.1, 0, .1):
            for j in (-.1, 0, .1): near[round(round(x[3], 1) + i, 1), round(round(x[4], 1) + j, 1)].append(x)
    f = os.path.join(src, f'{st}.more.csv')   # any other list of that state: kind, name, names, lat, lon
    for r in csv.DictReader(open(f, encoding='utf8')) if os.path.exists(f) else []:
        la, lo, N = float(r['lat']), float(r['lon']), {n.lower() for n in r['names'].split('|')}
        if not any(abs(x[3] - la) < .05 and abs(x[4] - lo) < .05 and N & {n.lower() for n in x[2].split('|')} for x in near.get((round(la, 1), round(lo, 1)), [])): add(r['kind'], r['names'].split('|'), la, lo)
    out = [list(x) for x in dict.fromkeys(map(tuple, out))]
    b = io.StringIO(); w = csv.writer(b, lineterminator='\n'); w.writerow(['kind', 'name', 'names', 'lat', 'lon', 'district']); w.writerows(out)
    f = os.path.join(dest, f'{st}.csv.gz')
    with open(f, 'wb') as h: h.write(gzip.compress(b.getvalue().encode(), 9, mtime=0))
    total += os.path.getsize(f)
    print(st, len(out), f'{os.path.getsize(f) >> 10} KB', [round(x, 2) for x in box], collections.Counter(r[0] for r in out).most_common(6), flush=True)
print(f'{total >> 10} KB in all')
