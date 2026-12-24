"""The ready places as small files for the app, in the same squares as places/v1.
Usage: tiles.py <out folder>. A place is [id, lat, lon, tags, spot, source]: spot 0 = exact, 1 = the government's survey, 2 = approximate;
source o = Overture, g = the survey, og = both. "all" holds every place, for the map and for names. m = contacts that OpenStreetMap's own places lack."""
import base64, collections, csv, glob, gzip, json, math, os, re, sys, unicodedata, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]
BASE, LEVELS, LEAF = 2, 6, 800; ALL_LEVELS, ALL_LEAF = 9, 500
COVER = dict(west=60, south=5, east=100, north=40, step=.1)
A = lambda v: {'amenity': v}; S = lambda v: {'shop': v}; O = lambda v: {'office': v}
KIND = {'school': (A('school'), 'schools'), 'college': (A('college'), 'schools'), 'coaching': (A('prep_school'), 'schools'), 'library': (A('library'), None), 'bank': (A('bank'), 'banks'), 'atm': (A('atm'), 'atm'), 'post office': (A('post_office'), 'post'),
  'hospital': (A('hospital'), 'hospital'), 'clinic': (A('clinic'), 'hospital'), 'lab': ({'healthcare': 'laboratory'}, 'labs'), 'medicine shop': (A('pharmacy'), 'pharmacy'), 'animal hospital': (A('veterinary'), None), 'fuel': (A('fuel'), 'fuel'), 'gas agency': (S('gas'), 'gas'),
  'food': (A('restaurant'), 'restaurants'), 'hotel': ({'tourism': 'hotel'}, 'hotels'), 'hall': (A('events_venue'), 'halls'), 'temple': ({**A('place_of_worship'), 'religion': 'hindu'}, 'worship'), 'mosque': ({**A('place_of_worship'), 'religion': 'muslim'}, 'worship'), 'church': ({**A('place_of_worship'), 'religion': 'christian'}, 'worship'), 'gurudwara': ({**A('place_of_worship'), 'religion': 'sikh'}, 'worship'),
  'gym': ({'leisure': 'fitness_centre'}, 'gyms'), 'salon': (S('beauty'), 'salons'), 'cinema': (A('cinema'), 'cinema'), 'panchayat': (A('townhall'), 'offices'), 'government office': (A('townhall'), 'offices'), 'police': (A('police'), 'offices'), 'court': (A('courthouse'), 'offices'), 'finance office': (O('financial'), None), 'insurance': (O('insurance'), None),
  'clothes and shoes': (S('clothes'), 'clothes'), 'mobile and electronics': (S('electronics'), 'electronics'), 'vehicles': (S('car'), 'garages'), 'hardware and building': (S('hardware'), 'hardware'), 'grocery': (S('convenience'), 'grocery'), 'shop': (S('yes'), None), 'studio': (S('photo'), None), 'computer and online centre': (S('copyshop'), None),
  'park': ({'leisure': 'park'}, 'parks'), 'stadium': ({'leisure': 'stadium'}, None), 'sight': ({'tourism': 'attraction'}, 'sights'), 'market': (A('marketplace'), None), 'cold store': (O('cold_storage'), None), 'property dealer': (O('estate_agent'), None), 'travel agency': (O('travel_agent'), None), 'lawyer': (O('lawyer'), None), 'courier': (O('courier'), None),
  'factory': (O('factory'), None), 'wholesaler': (S('wholesale'), None), 'office': (O('company'), None), 'business': (O('yes'), None), 'home services': (O('home_services'), None), 'printing shop': (S('copyshop'), None), 'laundry': (S('laundry'), None), 'pet shop': (S('pet'), None), 'bus stop': ({'highway': 'bus_stop'}, None), 'parking': (A('parking'), None)}
CAFE = re.compile(r'\bcafe\b|café|coffee|\bchai\b|\btea\b|bakery|ice ?cream|cake', re.I)
def phone(p): d = re.sub(r'[^\d+]', '', p or ''); return d if 8 <= len(d.strip('+')) <= 14 else ''
def web(u):
    u = (u or '').strip()
    if u and '//' not in u: u = 'https://' + u
    try: s = urllib.parse.urlsplit(u)
    except ValueError: return ''
    if s.scheme not in ('http', 'https') or '.' not in s.netloc: return ''
    q = [(k, v) for k, v in urllib.parse.parse_qsl(s.query) if not re.match(r'utm|fbclid|gclid', k, re.I)]
    path = re.sub(r'utm_?source.*$', '', s.path); u = urllib.parse.urlunsplit((s.scheme, s.netloc, path, urllib.parse.urlencode(q), '')); return u if len(u) <= 200 else ''
def address(c):
    out = []
    for part in ((c['address'] or '').split(',') + [c['town'] or '']):
        part = re.sub(r'\s+', ' ', part).strip(' .-')
        if part and part.lower() not in (x.lower() for x in out): out.append(part)
    t = ', '.join(out)[:140]; return t + (', ' if t else '') + c['pin'] if re.fullmatch(r'\d{6}', c['pin'] or '') and c['pin'] not in t else t
contacts = {c['id']: c for c in csv.DictReader(gzip.open(HERE + '/contacts.csv.gz', 'rt'))}
P, M, count = [], {}, collections.Counter()
for f in sorted(glob.glob(HERE + '/*.members.csv.gz')):
    st = f.split('/')[-1].split('.')[0]; mem = collections.defaultdict(list)
    for r in csv.DictReader(gzip.open(f, 'rt')): mem[r['id']].append((r['overture'], r['osm']))
    for r in csv.DictReader(gzip.open(f'{HERE}/{st}.csv.gz', 'rt')):
        if r['trust'] == 'low' or r['spot'] not in ('exact', 'survey', 'approximate') or not r['name']: continue
        cs = [contacts[o] for o, _ in mem[r['id']] if o in contacts]; extra = {}
        ph = next((phone(c['phone']) for c in cs if phone(c['phone'])), ''); wb = next((web(c['web']) for c in cs if web(c['web'])), ''); ad = max((address(c) for c in cs), key=len, default='')
        if ph: extra['phone'] = ph
        if wb: extra['website'] = wb
        if ad: extra['addr:full'] = ad
        if 'osm' in r['sources']:
            o = next((o for _, o in mem[r['id']] if o), '')
            if o and extra: M[o] = (extra, KIND.get(r['kind'], ({}, None))[1])
            continue
        tags, cat = KIND.get(r['kind'], (O('yes'), None)); tags = {'name': r['name'], **tags}
        if r['kind'] == 'food' and CAFE.search(r['name']): tags['amenity'], cat = 'cafe', 'cafes'
        if r['hindi']: tags['name:hi'] = r['hindi']
        i = ('o' if len(r['id']) > 30 else '') + r['id'].replace('-', '')
        if i[0] == 'g': i = f"g{st[0]}{i[1:]}"
        P.append([i, round(float(r['lat']), 5), round(float(r['lon']), 5), {**tags, **extra}, {'exact': 0, 'survey': 1, 'approximate': 2}[r['spot']], ('o' if 'overture' in r['sources'] else '') + ('g' if 'gov' in r['sources'] else ''), cat]); count[r['kind']] += 1
assert len({p[0] for p in P}) == len(P)
def key(level, lat, lon): s = BASE / 2 ** level; return f'{level}_{math.floor((lon + 180) / s)}_{math.floor((lat + 90) / s)}'
def cut(L, leaf, deepest, level=0, out=None):
    out = {} if out is None else out; g = collections.defaultdict(list)
    for p in L: g[key(level, p[1], p[2])].append(p)
    for k, v in g.items():
        if len(v) > leaf and level < deepest: cut(v, leaf, deepest, level + 1, out)
        else: out[k] = v
    return out
os.makedirs(OUT, exist_ok=True); leaves = {}; sizes = []; where = {}
osm = {}   # where OpenStreetMap's places lie, to put their contacts in the right file
for st in ('bihar', 'uttar_pradesh', 'jharkhand', 'delhi'):
    for r in csv.DictReader(gzip.open(f'{HERE}/{st}.csv.gz', 'rt')):
        if r['id'] in M: osm[r['id']] = (float(r['lat']), float(r['lon']))
cats = collections.defaultdict(list)
for p in P:
    if p[6]: cats[p[6]].append(p)
for c, L in [*sorted(cats.items()), ('all', P)]:
    T = cut(L, *((ALL_LEAF, ALL_LEVELS) if c == 'all' else (LEAF, LEVELS))); os.makedirs(f'{OUT}/{c}', exist_ok=True); give = collections.defaultdict(dict)
    for o, (x, k) in M.items():
        if c in ('all', k) and o in osm:
            hit = next((key(l, *osm[o]) for l in range(ALL_LEVELS + 1) if key(l, *osm[o]) in T), None)
            if hit: give[hit][o] = x
    for k, v in T.items():
        d = {'p': [q[:6] for q in v]}
        if give[k]: d['m'] = give[k]
        b = json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(); open(f'{OUT}/{c}/{k}.json', 'wb').write(b); sizes.append((len(b), len(gzip.compress(b)), c, k, len(v)))
    leaves[c] = ' '.join(T)
cols, rows = 400, 350; bits = bytearray(cols * rows // 8)
def cover(la, lo): x, y = math.floor((lo - 60) / .1 + 1e-9), math.floor((la - 5) / .1 + 1e-9); i = y * cols + x; bits[i >> 3] |= 1 << (i & 7)
for p in P: cover(p[1], p[2])
json.dump({'v': 1, 'built': os.environ.get('BUILT', ''), 'places': len(P), 'counts': {c: len(v) for c, v in cats.items()}, 'grid': {'base': BASE, 'levels': LEVELS}, 'all': {'base': BASE, 'levels': ALL_LEVELS}, 'cover': {**COVER, 'cols': cols, 'rows': rows, 'bits': base64.b64encode(bits).decode()},
  'credit': 'Overture Maps Foundation; PMGSY rural facilities, Government of India', 'leaves': leaves}, open(OUT + '/index.json', 'w'), separators=(',', ':'))
s = [x for x in sizes if x[2] == 'all']; print('places', len(P), 'files', len(sizes), 'MB', round(sum(x[0] for x in sizes) / 1e6), 'packed MB', round(sum(x[1] for x in sizes) / 1e6), 'index kB', os.path.getsize(OUT + '/index.json') // 1000, '| all: files', len(s), 'biggest', max(s), 'median packed kB', sorted(x[1] for x in s)[len(s) // 2] / 1000, '| OSM places given contacts', len(M), '| biggest category files', sorted(sizes)[-3:])
print(count.most_common(12), {c: len(v) for c, v in cats.items()}); print(sum(p[4] == 0 for p in P), sum(p[4] == 1 for p in P), sum(p[4] == 2 for p in P), 'phone', sum('phone' in p[3] for p in P), 'web', sum('website' in p[3] for p in P), 'address', sum('addr:full' in p[3] for p in P))
for p in P[5000::60000]: print(p)
