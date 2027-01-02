#!/usr/bin/env python3
"""Makes gazetteer.csv.gz, the places that match.py looks for in the titles of videos.

  python3 videos/gazetteer.py <folder with <state>.osm.json, .dist.json, .wd.json>   (run by hand, not every week)

Sources: OpenStreetMap (ODbL), Wikidata (CC0) and the lists in states/."""
import csv, gzip, io, json, os, re, sys
from shapely.geometry import Point, LineString, MultiLineString
from shapely.ops import polygonize, unary_union
from shapely.prepared import prep
here = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[1]
load = lambda f: json.load(open(os.path.join(src, f))) if os.path.exists(os.path.join(src, f)) else []
TOWN = {'city', 'town', 'village', 'suburb', 'locality', 'island', 'islet', 'district'}
out = []
def kind_of(t):
    for k in ('tourism', 'historic', 'natural', 'waterway', 'leisure', 'boundary', 'amenity', 'man_made', 'place', 'building'):
        if k in t and t[k] not in ('yes', 'no'): return t[k]
    return 'place'
for st in ('bihar', 'kerala'):
    D = []
    for r in load(f'{st}.dist.json'):
        lines = [LineString([(p['lon'], p['lat']) for p in m['geometry']]) for m in r.get('members', []) if m['type'] == 'way' and len(m.get('geometry', [])) > 1 and m.get('role') != 'inner']
        poly = unary_union(list(polygonize(unary_union(lines)))); t = r['tags']; name = re.sub(r'\s+District$', '', t.get('name:en') or t['name'])
        D.append((name, prep(poly))); c = poly.representative_point()
        out.append([st, 'district', name, '|'.join(filter(None, {name, t.get('name'), t.get('name:hi'), t.get('name:ml'), t.get('alt_name')})), round(c.y, 5), round(c.x, 5), name])
    where = lambda la, lo: next((n for n, p in D if p.contains(Point(lo, la))), '')
    def add(kind, names, la, lo):
        names = list(dict.fromkeys(n.strip() for n in names if n and n.strip())); d = where(la, lo)
        if names and d: out.append([st, kind, names[0], '|'.join(names), round(la, 5), round(lo, 5), d])
    for f in (f'{st}.osm.json', f'{st}.pl.json'):
        for e in load(f):
            t, c = e['tags'], e.get('center', e)
            if 'lat' not in c: continue
            add(kind_of(t), [t.get('name:en'), t['name'], *[t[k] for k in ('name:hi', 'name:ml', 'alt_name', 'alt_name:en', 'official_name', 'old_name', 'loc_name', 'int_name') if k in t]], c['lat'], c['lon'])
    for r in load(f'{st}.wd.json'):
        m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['c']['value']); kinds = r.get('kinds', {}).get('value', '')
        if not m or re.search(r'constituency|railway station|assembly|block of|tehsil|taluk|school|college|hospital|division|company|event|battle', kinds, re.I): continue
        k = 'village' if re.search(r'village|human settlement|census town|gram panchayat', kinds) else 'town' if re.search(r'\b(city|town|municipality)', kinds) else 'district' if 'district of India' in kinds else kinds.split('|')[0] or 'place'
        add(k, r['names']['value'].split('|'), float(m[2]), float(m[1]))
    for r in csv.DictReader(io.TextIOWrapper(gzip.open(os.path.join(here, '..', 'states', f'{st}.csv.gz')), encoding='utf8')):
        if r['trust'] == 'low' or r['spot'] not in ('exact', 'survey'): continue
        if re.search(r'attraction|temple|worship|museum|park|historic|monument|waterfall|beach|lake|view|zoo|mosque|church|gurud|dam\b|nature|garden|fort|palace|cave|planet|island|peak|monaster|shrine', r['kind'] + ' ' + (r['name'] if not re.search(r'hotel|store|shop|school|bank|clinic|resort|hospital|travels|studio|restaurant|caf|hall|coll|atm|lodge', r['name'], re.I) else ''), re.I):
            add(r['kind'], [r['name'], r['hindi']], float(r['lat']), float(r['lon']))
b = io.StringIO(); w = csv.writer(b, lineterminator='\n'); w.writerow(['state', 'kind', 'name', 'names', 'lat', 'lon', 'district']); w.writerows(out)
with open(os.path.join(here, 'gazetteer.csv.gz'), 'wb') as f: f.write(gzip.compress(b.getvalue().encode(), 9, mtime=0))
import collections; print(len(out), collections.Counter(r[0] for r in out), os.path.getsize(os.path.join(here, 'gazetteer.csv.gz')))
print(collections.Counter(r[1] for r in out).most_common(40))
