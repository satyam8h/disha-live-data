"""The ready places as small files for the app, in the same squares as places/v1. Run every week by places.yml.
Usage: tiles.py <out folder> [folder with the places of OpenStreetMap, as places/make.sh wrote them]. With the second one, places
that OpenStreetMap has by now are left out, and their phone number and website go to its own place. A place is [id, lat, lon, tags, spot, source]: spot 0 = exact, 1 = the government's survey, 2 = approximate;
source o = Overture, g = the survey, og = both. "all" holds every place, for the map and for names. m = contacts that OpenStreetMap's own places lack."""
import base64, collections, csv, glob, gzip, json, math, os, re, statistics, sys, unicodedata, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; sys.path.insert(0, HERE)
from rules import words, alike, fits, FAR, KW, latin, MILITARY, DUTY
CODE = dict(bihar='b', uttar_pradesh='u', jharkhand='j', delhi='d', west_bengal='w', madhya_pradesh='m', rajasthan='r', maharashtra='h',
  karnataka='k', tamil_nadu='t', telangana='l', andhra_pradesh='a', kerala='e', gujarat='g',
  punjab='pb', haryana='hr', odisha='od', assam='as', chhattisgarh='cg', uttarakhand='uk', himachal_pradesh='hp', jammu_and_kashmir='jk', ladakh='la', goa='ga', arunachal_pradesh='ar', manipur='mn', meghalaya='ml', mizoram='mz', nagaland='nl', sikkim='sk',
  tripura='tr', chandigarh='ch', puducherry='py', dadra_nagar_haveli_daman_diu='dh', andaman_nicobar='an', lakshadweep='ld')   # ids are kept on phones: never change one
BASE, LEVELS, LEAF = 2, 6, 800; ALL_LEVELS, ALL_LEAF = 9, 500
COVER = dict(west=60, south=5, east=100, north=40, step=.1)
A = lambda v: {'amenity': v}; S = lambda v: {'shop': v}; O = lambda v: {'office': v}
KIND = {'school': (A('school'), 'schools'), 'college': (A('college'), 'schools'), 'coaching': (A('prep_school'), 'schools'), 'library': (A('library'), None), 'bank': (A('bank'), 'banks'), 'atm': (A('atm'), 'atm'), 'post office': (A('post_office'), 'post'),
  'hospital': (A('hospital'), 'hospital'), 'clinic': (A('clinic'), 'hospital'), 'lab': ({'healthcare': 'laboratory'}, 'labs'), 'medicine shop': (A('pharmacy'), 'pharmacy'), 'animal hospital': (A('veterinary'), None), 'fuel': (A('fuel'), 'fuel'), 'gas agency': (S('gas'), 'gas'),
  'food': (A('restaurant'), 'restaurants'), 'hotel': ({'tourism': 'hotel'}, 'hotels'), 'hall': (A('events_venue'), 'halls'), 'temple': ({**A('place_of_worship'), 'religion': 'hindu'}, 'worship'), 'mosque': ({**A('place_of_worship'), 'religion': 'muslim'}, 'worship'), 'church': ({**A('place_of_worship'), 'religion': 'christian'}, 'worship'), 'gurudwara': ({**A('place_of_worship'), 'religion': 'sikh'}, 'worship'),
  'gym': ({'leisure': 'fitness_centre'}, 'gyms'), 'salon': (S('beauty'), 'salons'), 'cinema': (A('cinema'), 'cinema'), 'panchayat': (A('townhall'), 'offices'), 'government office': (A('townhall'), 'offices'), 'police': (A('police'), 'offices'), 'fire station': (A('fire_station'), 'offices'), 'court': (A('courthouse'), 'offices'), 'finance office': (O('financial'), None), 'insurance': (O('insurance'), None),
  'clothes and shoes': (S('clothes'), 'clothes'), 'mobile and electronics': (S('electronics'), 'electronics'), 'vehicles': (S('car'), 'garages'), 'hardware and building': (S('hardware'), 'hardware'), 'grocery': (S('convenience'), 'grocery'), 'shop': (S('yes'), None), 'studio': (S('photo'), None), 'computer and online centre': (S('copyshop'), None),
  'park': ({'leisure': 'park'}, 'parks'), 'stadium': ({'leisure': 'stadium'}, None), 'sight': ({'tourism': 'attraction'}, 'sights'), 'market': (A('marketplace'), None), 'cold store': (O('cold_storage'), None), 'property dealer': (O('estate_agent'), None), 'travel agency': (O('travel_agent'), None), 'lawyer': (O('lawyer'), None), 'courier': (O('courier'), None),
  'factory': (O('factory'), None), 'wholesaler': (S('wholesale'), None), 'office': (O('company'), None), 'business': (O('yes'), None), 'home services': (O('home_services'), None), 'printing shop': (S('copyshop'), None), 'laundry': (S('laundry'), None), 'pet shop': (S('pet'), None), 'bus stop': ({'highway': 'bus_stop'}, None), 'parking': (A('parking'), None)}
INDIAN = re.compile('[\u0900-\u0d7f]')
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
contacts = {c['id']: c for f in sorted(glob.glob(HERE + '/*.contacts.csv.gz')) for c in csv.DictReader(gzip.open(f, 'rt'))}
far, P, M, count = [], [], {}, collections.Counter()
for f in sorted(glob.glob(HERE + '/*.members.csv.gz')):
    st = f.split('/')[-1].split('.')[0]; mem = collections.defaultdict(list)
    for r in csv.DictReader(gzip.open(f, 'rt')): mem[r['id']].append((r['overture'], r['osm']))
    for r in csv.DictReader(gzip.open(f'{HERE}/{st}.csv.gz', 'rt')):
        if r['trust'] == 'low' or r['spot'] not in ('exact', 'survey', 'approximate') or not r['name']: continue
        if r['kind'] in DUTY and MILITARY.search(r['name']) and 'antonment board' not in r['name'].lower(): continue
        cs = [contacts[o] for o, _ in mem[r['id']] if o in contacts]; extra = {}
        ph = next((phone(c['phone']) for c in cs if phone(c['phone'])), ''); wb = next((web(c['web']) for c in cs if web(c['web'])), ''); ad = max((address(c) for c in cs), key=len, default='')
        if ph: extra['phone'] = ph
        if wb: extra['website'] = wb
        if ad: extra['addr:full'] = ad
        if 'osm' in r['sources']:
            o = next((o for _, o in mem[r['id']] if o), '')
            if o and extra: M[o] = (extra, KIND.get(r['kind'], ({}, None))[1])
            continue
        if r['kind'] == 'bank' and re.search(r'\b(blood|eye|milk) ?bank', r['name'], re.I): r['kind'] = 'clinic'
        tags, cat = KIND.get(r['kind'], (O('yes'), None)); tags = {'name': r['name'], **tags}
        if r['kind'] == 'food' and CAFE.search(r['name']): tags['amenity'], cat = 'cafe', 'cafes'
        if r['hindi']: tags['name:hi'] = r['hindi']
        if INDIAN.search(r['name']): tags['name:latn'] = re.sub(r'\s+', ' ', latin(r['name'])).strip()   # only to search by, with English letters
        i = ('o' if len(r['id']) > 30 else '') + r['id'].replace('-', '')
        if i[0] == 'g': i = f"g{CODE[st]}{i[1:]}"
        P.append([i, round(float(r['lat']), 5), round(float(r['lon']), 5), {**tags, **extra}, {'exact': 0, 'survey': 1, 'approximate': 2}[r['spot']], ('o' if 'overture' in r['sources'] else '') + ('g' if 'gov' in r['sources'] else ''), cat, r['kind']]); count[r['kind']] += 1
assert len({p[0] for p in P}) == len(P)
# Opening hours from the companies' own branch lists and photos of Wikimedia Commons (README.md says how they were chosen), by place id. They count only while the place has the same name.
more = collections.defaultdict(dict); CARD = ('opening_hours', 'hours:by', 'photo')
for r in csv.DictReader(gzip.open(HERE + '/hours.csv.gz', 'rt')): more[r['id']].update({'name': r['name'], 'opening_hours': r['hours'], 'hours:by': r['brand']})
for r in csv.DictReader(gzip.open(HERE + '/photos.csv.gz', 'rt')): more[r['id']].update({'name': r['name'], 'photo': '|'.join((r['file'], r['author'], r['licence']))})
def card(i, tags):
    m = more.get(i, {}); return {k: m[k] for k in CARD if k in m and not (k != 'photo' and tags.get('opening_hours'))} if m.get('name') == tags.get('name') else {}
for p in P: p[3].update(card(p[0], p[3]))

# Does an approximate place lie where its own address says? Where roads and areas are is learned from the addresses themselves: a name
# that 8 or more places within about 40 km share, and most of them within 1 km of its middle. Towns are too large to tell anything.
GENERAL = re.compile(r'(near|opp|opposite|behind|beside|above|below|shop|flat|plot|house|floor|block|sector|ward|main (road|bazar|market)|station road|bus stand|road no|ring road|india|bihar|delhi|new delhi|jharkhand|uttar pradesh|up|\d)\b', re.I)
towns = {(c['town'] or '').strip().lower() for c in contacts.values()}
def areas(text):
    for x in re.split(r'[,;/()]| near | opp\.? | opposite | behind | above | beside ', text, flags=re.I):
        x = re.sub(r'\s+', ' ', re.sub(r'\brd\b', 'road', re.sub(r'[^a-z0-9 ]', ' ', x.lower()))).strip()
        x = re.sub(r'\b(bihar|india|\d{6})\b', '', x).strip()
        if len(x) >= 5 and len(x.split()) <= 4 and x not in towns and not GENERAL.match(x): yield x
km = lambda a, b: math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(a[0])))
def named(p): return {(x, round(p[1] * 2.5), round(p[2] * 2.5)) for x in areas(p[3].get('addr:full', ''))}
groups = collections.defaultdict(list)
for p in P:
    for k in named(p): groups[k].append(p[1:3])
middle = {}
for k, L in groups.items():
    c = (statistics.median(a for a, _ in L), statistics.median(b for _, b in L)) if len(L) >= 8 else None
    if c and sum(km(c, q) < 1 for q in L) / len(L) >= .6: middle[k] = c
off, tested = set(), collections.Counter()
for p in P:
    d = min((km(middle[k], p[1:3]) for k in named(p) if k in middle), default=None)
    if d is None: continue
    tested['under 1 km' if d < 1 else '1 to 2 km' if d < 2 else 'over 2 km'] += 1
    if d >= 2 and p[4] == 2: off.add(p[0]); far.append((round(d, 1), p[3]['name'], p[3]['addr:full'])) if len(off) % 200 == 0 else None
print('address against spot:', dict(tested), '| names learned', len(middle), '| left out', len(off)); print(*far, sep='\n')
P = [p for p in P if p[0] not in off]

# ---------- places that OpenStreetMap has by now
where_osm, cards = {}, {}
if len(sys.argv) > 2:
    OSM = {'atm': 'atm', 'banks': 'bank', 'cafes': 'food', 'cinema': 'cinema', 'fuel': 'fuel', 'grocery': 'grocery', 'gyms': 'gym', 'hospital': 'hospital', 'hotels': 'hotel', 'parks': 'park', 'pharmacy': 'medicine shop', 'restaurants': 'food', 'shopping': 'shop', 'sights': 'sight', 'worship': 'temple',
      'schools': 'school', 'offices': 'government office', 'post': 'post office', 'labs': 'lab', 'gas': 'gas agency', 'electronics': 'mobile and electronics', 'clothes': 'clothes and shoes', 'hardware': 'hardware and building', 'garages': 'vehicles', 'salons': 'salon', 'halls': 'hall'}
    CELL = .015; near = collections.defaultdict(list); have = {(math.floor(p[1] / .1), math.floor(p[2] / .1)) for p in P}; n = 0
    for f in glob.glob(sys.argv[2] + '/*/*.json'):
        c = f.split('/')[-2]; d = json.load(open(f))
        for i, la, lo, t in d.get('p', ()) if isinstance(d, dict) else ():
            if i in more and (x := card(i, t)): cards[i] = (x, c, la, lo)
            if c not in OSM: continue
            name = t.get('name:en') or t.get('name')
            if name and (math.floor(la / .1), math.floor(lo / .1)) in have:
                w = [tuple(x) for x in {tuple(words(v)) for v in (t.get('name'), t.get('name:en'), t.get('name:hi')) if v} if x]; near[math.floor(la / CELL), math.floor(lo / CELL)].append((i, la, lo, w, OSM[c], c)); n += 1
    assert n > 20000, f'only {n} places of OpenStreetMap'
    twin = {}
    for p in P:
        w = tuple(words(p[3]['name'])); k = p[7]; general = all(x in KW for x in w); best = None
        reach = min(FAR.get(k, 250), 200 if general else 1300)
        for x in range(-1, 2):
            for y in range(-1, 2):
                for i, la, lo, names, kk, c in near.get((math.floor(p[1] / CELL) + x, math.floor(p[2] / CELL) + y), ()):
                    d = km((la, lo), p[1:3]) * 1000
                    if d <= reach and fits(k, kk) and any(alike((w, k), (v, kk)) >= .9 for v in names) and (not best or d < best[0]): best = (d, i, c, la, lo)
        if best: twin[p[0]] = best
    assert len(twin) < len(P) * .5, f'{len(twin)} of {len(P)} are the same as in OpenStreetMap'
    for p in P:
        if p[0] in twin:
            _, i, c, la, lo = twin[p[0]]; extra = {q: p[3][q] for q in ('phone', 'website', 'addr:full', *CARD) if q in p[3]}
            if extra: M[i] = ({**extra, **M.get(i, ({}, c))[0]}, c); where_osm[i] = (la, lo)
    print('OpenStreetMap now has', len(twin), 'of them, by kind', collections.Counter(p[7] for p in P if p[0] in twin).most_common(12))
    P = [p for p in P if p[0] not in twin]
    for i, (x, c, la, lo) in cards.items(): M[i] = ({**M.get(i, ({}, c))[0], **x}, M.get(i, ({}, c))[1] or c); where_osm[i] = (la, lo)
assert len(P) > 1500000, f'only {len(P)} places left'

def key(level, lat, lon): s = BASE / 2 ** level; return f'{level}_{math.floor((lon + 180) / s)}_{math.floor((lat + 90) / s)}'
def cut(L, leaf, deepest, level=0, out=None):
    out = {} if out is None else out; g = collections.defaultdict(list)
    for p in L: g[key(level, p[1], p[2])].append(p)
    for k, v in g.items():
        if len(v) > leaf and level < deepest: cut(v, leaf, deepest, level + 1, out)
        else: out[k] = v
    return out
os.makedirs(OUT, exist_ok=True); leaves = {}; sizes = []; where = {}
osm = dict(where_osm)   # where OpenStreetMap's places lie, to put their contacts in the right file
for st in CODE:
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
        b = json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(); z = gzip.compress(b, 9, mtime=0); open(f'{OUT}/{c}/{k}.json.gz', 'wb').write(z); sizes.append((len(b), len(z), c, k, len(v)))
    leaves[c] = ' '.join(T)
cols, rows = 400, 350; bits = bytearray(cols * rows // 8)
def cover(la, lo): x, y = math.floor((lo - 60) / .1 + 1e-9), math.floor((la - 5) / .1 + 1e-9); i = y * cols + x; bits[i >> 3] |= 1 << (i & 7)
for p in P: cover(p[1], p[2])
json.dump({'v': 2, 'built': os.environ.get('BUILT', ''), 'places': len(P), 'counts': {c: len(v) for c, v in cats.items()}, 'grid': {'base': BASE, 'levels': LEVELS}, 'all': {'base': BASE, 'levels': ALL_LEVELS}, 'cover': {**COVER, 'cols': cols, 'rows': rows, 'bits': base64.b64encode(bits).decode()},
  'credit': 'Overture Maps Foundation; PMGSY rural facilities, Government of India', 'leaves': leaves}, open(OUT + '/index.json', 'w'), separators=(',', ':'))
s = [x for x in sizes if x[2] == 'all']; print('places', len(P), 'files', len(sizes), 'MB', round(sum(x[0] for x in sizes) / 1e6), 'packed MB', round(sum(x[1] for x in sizes) / 1e6), 'index kB', os.path.getsize(OUT + '/index.json') // 1000, '| all: files', len(s), 'biggest', max(s), 'median packed kB', sorted(x[1] for x in s)[len(s) // 2] / 1000, '| OSM places given contacts', len(M), '| biggest category files', sorted(sizes)[-3:])
print('on cards:', {q: (sum(q in p[3] for p in P), sum(q in x for x, _ in M.values())) for q in CARD}); print(count.most_common(12), {c: len(v) for c, v in cats.items()}); print(sum(p[4] == 0 for p in P), sum(p[4] == 1 for p in P), sum(p[4] == 2 for p in P), 'phone', sum('phone' in p[3] for p in P), 'web', sum('website' in p[3] for p in P), 'address', sum('addr:full' in p[3] for p in P))
for p in P[5000::60000]: print(p)
