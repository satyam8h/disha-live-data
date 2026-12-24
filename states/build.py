"""One checked list of places for one state, from OpenStreetMap (Disha's own files), Overture and the government's rural survey.
Usage: build.py <state> <data folder>. Writes states/<state>.csv.gz and states/<state>.json.
Official lists (bank branches, post offices, schools, PIN code areas) only check a place. No position or text is copied from them."""
import collections, csv, glob, gzip, io, json, math, os, re, sqlite3, statistics, struct, sys, unicodedata, zipfile, zlib, random
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ['STATE'] = sys.argv[1]
import rules as R
from rules import words, alike, kind, fits, FAR, KW, PLACE, COMMON
csv.field_size_limit(10**9)
ST, DATA = sys.argv[1], sys.argv[2]; LABEL = ST.replace('_', ' ').title()
rep = collections.OrderedDict(state=LABEL); drop = collections.Counter()
log = lambda *a: print(f'[{ST}]', *a, flush=True)
squash = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s or '')).strip()

# ---------- the state's outline
ring = json.load(open(f'{HERE}/{ST}.outline.txt')); polys = [np.array(p[0]) for p in ([ring['coordinates']] if ring['type'] == 'Polygon' else ring['coordinates'])]
def cross(ringxy, X, Y):
    """which of the points (X, Y) are inside one ring: odd number of crossings"""
    out = np.zeros(len(X), bool); x1, y1 = ringxy[:-1, 0], ringxy[:-1, 1]; x2, y2 = ringxy[1:, 0], ringxy[1:, 1]
    for a in range(0, len(X), 4000):
        x, y = X[a:a + 4000, None], Y[a:a + 4000, None]; c = (y1 > y) != (y2 > y)
        with np.errstate(divide='ignore', invalid='ignore'): out[a:a + 4000] = (np.sum(c & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1), 1) % 2).astype(bool)
    return out
def inside(la, lo):
    X, Y = np.asarray(lo, float), np.asarray(la, float); r = np.zeros(len(X), bool)
    for p in polys: r ^= cross(p, X, Y)
    return r
W, S = min(p[:, 0].min() for p in polys), min(p[:, 1].min() for p in polys); E, N = max(p[:, 0].max() for p in polys), max(p[:, 1].max() for p in polys)
KX, KY = 111320 * math.cos(math.radians((S + N) / 2)), 110800.   # metres in one degree here
def far(a, b): return math.hypot((a['lat'] - b['lat']) * KY, (a['lon'] - b['lon']) * KX)
xy = lambda L: np.array([[p[1] * KX, p[0] * KY] for p in L]).reshape(-1, 2)

# ---------- PIN code areas (DataMeet)
def pins():
    b = f'{DATA}/geo/india-geodata/data/postal/pincodes-datameet/india_pincodes.'
    raw = b''.join(open(b + f'shp.z0{i}', 'rb').read() for i in range(1, 6)) + open(b + 'shp.zip', 'rb').read()
    o = raw.find(b'PK\x03\x04'); nl, el = struct.unpack('<HH', raw[o + 26:o + 30]); shp = zlib.decompressobj(-15).decompress(raw[o + 30 + nl + el:])
    z = zipfile.ZipFile(b + 'dbf.zip'); dbf = z.read(z.namelist()[0]); _, hl, rl = struct.unpack('<IHH', dbf[4:12]); F = []; q = 32
    while dbf[q] != 13: F.append((dbf[q:q + 11].split(b'\0')[0].decode(), dbf[q + 16])); q += 32
    q, i, out = 100, 0, {}
    while q < len(shp):
        ln = struct.unpack('>I', shp[q + 4:q + 8])[0] * 2; b = shp[q + 8:q + 8 + ln]; q += 8 + ln
        if struct.unpack('<I', b[:4])[0] in (5, 15, 25):
            x0, y0, x1, y1 = struct.unpack('<4d', b[4:36])
            if x1 > W - .3 and x0 < E + .3 and y1 > S - .3 and y0 < N + .3:
                n, m = struct.unpack('<II', b[36:44]); parts = list(struct.unpack(f'<{n}I', b[44:44 + 4 * n])) + [m]; pts = np.frombuffer(b, '<f8', m * 2, 44 + 4 * n).reshape(-1, 2)
                r = dbf[hl + i * rl + 1:hl + (i + 1) * rl]; rec = {}; k = 0
                for a, l in F: rec[a] = r[k:k + l].decode('utf8', 'ignore').strip(); k += l
                e = out.setdefault(rec['pincode'][:6], dict(rings=[], office=rec['officename'], district=rec['district'], state=rec['state'])); e['rings'] += [pts[parts[k]:parts[k + 1]] for k in range(n)]
        i += 1
    return out
PIN = pins(); log('PIN areas near the state', len(PIN))
def outside(pin, la, lo):
    """metres from a point to the edge of a PIN's area"""
    best = 1e18; x, y = lo * KX, la * KY
    for r in PIN[pin]['rings']:
        X, Y = r[:, 0] * KX, r[:, 1] * KY; x1, y1, dx, dy = X[:-1], Y[:-1], np.diff(X), np.diff(Y); L = dx * dx + dy * dy
        t = np.clip(((x - x1) * dx + (y - y1) * dy) / np.where(L == 0, 1, L), 0, 1); best = min(best, float(np.min((x1 + t * dx - x) ** 2 + (y1 + t * dy - y) ** 2)))
    return best ** .5
def pin_of(la, lo):
    """the PIN area that each point lies in"""
    la, lo = np.asarray(la, float), np.asarray(lo, float); o = np.argsort(la); out = np.full(len(la), '', object)
    for p, e in PIN.items():
        A = np.vstack(e['rings']); x0, y0 = A.min(0); x1, y1 = A.max(0); i = o[np.searchsorted(la, y0, sorter=o):np.searchsorted(la, y1, sorter=o)]; i = i[(lo[i] >= x0) & (lo[i] <= x1)]
        if len(i):
            r = np.zeros(len(i), bool)
            for g in e['rings']: r ^= cross(g, lo[i], la[i])
            out[i[r]] = p
    return out

# ---------- read the three sources
g = f'{DATA}/gov/rural-facilities-pmgsy/pmgsy_facilities_{ST.replace("tamil_nadu", "tamilnadu").replace("puducherry", "pondicherry")}.csv'; gov = list(csv.DictReader(open(g))) if os.path.exists(g) else []
raw = list(csv.DictReader(gzip.open(f'{HERE}/{ST}.overture.csv.gz', 'rt')))
for r in raw: r['lat'], r['lon'], r['conf'] = float(r['lat']), float(r['lon']), float(r['conf']); r['pin'] = r['pin'].replace(' ', '')
mine = {p: e for p, e in PIN.items() if LABEL.split()[0].lower() in e['state'].lower()}
area = lambda s: ' '.join(words(s))
villages = {area(r[k]) for r in gov for k in ('Habitation Name', 'Block', 'District')} | {area(re.sub(r'\b[BSHG]\.? ?P?\.? ?O\b\.?', '', e['office'])) for e in mine.values()} | {area(e['district']) for e in mine.values()}
towns = collections.Counter(area(r['town']) for r in raw); villages |= {t for t, n in towns.items() if n >= 40}; villages.discard('')
nm = collections.Counter(w for v in villages for w in v.split()); GODS = set(words('shiv ram krishna hanuman durga kali laxmi lakshmi gandhi ganesh sai guru'))
PLACE.update(w for w in nm if len(w) >= 4 and w not in KW and w not in GODS)
P = []
OSM = {'atm': 'atm', 'banks': 'bank', 'cafes': 'food', 'cinema': 'cinema', 'ev': 'charging', 'fuel': 'fuel', 'grocery': 'grocery', 'gyms': 'gym', 'hospital': 'hospital', 'hotels': 'hotel', 'parking': 'parking', 'parks': 'park', 'pharmacy': 'medicine shop', 'restaurants': 'food', 'shopping': 'shop', 'sights': 'sight', 'toilets': 'toilets', 'transit': 'bus stop', 'worship': 'temple', 'schools': 'school', 'offices': 'government office', 'post': 'post office', 'labs': 'lab', 'gas': 'gas agency', 'electronics': 'mobile and electronics', 'clothes': 'clothes and shoes', 'hardware': 'hardware and building', 'garages': 'vehicles', 'salons': 'salon', 'halls': 'hall'}
seen = {}
for f in glob.glob(f'{DATA}/placesdata/v1/*/*.json'):
    k = f.split('/')[-2]
    if k in OSM:
        for i, la, lo, t in json.load(open(f))['p']:
            if S <= la <= N and W <= lo <= E and i not in seen: seen[i] = (la, lo, t, k)
I = list(seen); ok = inside([seen[i][0] for i in I], [seen[i][1] for i in I])
for i, y in zip(I, ok):
    if not y: continue
    la, lo, t, k = seen[i]; g = OSM[k]
    if k == 'worship': g = {'muslim': 'mosque', 'christian': 'church', 'sikh': 'gurudwara'}.get(t.get('religion'), 'temple')
    if k == 'transit' and t.get('railway') in ('station', 'halt'): g = 'metro station' if t.get('station') == 'subway' or t.get('subway') == 'yes' or 'metro' in (t.get('network', '') + t.get('operator', '')).lower() else 'railway station'
    if k == 'hospital' and t.get('amenity') in ('clinic', 'doctors'): g = 'clinic'
    if k == 'schools' and t.get('amenity') in ('college', 'university'): g = 'college'
    if k == 'offices' and t.get('amenity') == 'police': g = 'police'
    P.append(dict(src='osm', id=i, name=squash(t.get('name:en') or t.get('name')), alt=t.get('name:hi') or (t.get('name') if t.get('name:en') and t.get('name') != t.get('name:en') else '') or '', kind=g, lat=la, lon=lo, phone=bool(t.get('phone') or t.get('contact:phone')), web=bool(t.get('website') or t.get('contact:website')), hours=bool(t.get('opening_hours')), conf=1, same='', pin='', town=''))
rep['openstreetmap (Disha now)'] = len(P); rep['overture, score 0.5 or more'] = len(raw); rep['government survey'] = len(gov)
AREA = re.compile(r'.*\b(chowk|chauk|tola|nagar|colony|mohalla|village|road|gola|panchayat|enclave|vihar|sector[ -]?\d*|block [a-z0-9]+|चौक|गांव|गाँव|ग्राम|पंचायत|नगर|कॉलोनी)', re.I)
PAGE = re.compile(r'\b(party|morcha|yuva|sena|sangh|samiti|sangathan|foundation|trust|ngo|fans?|friends|group of|news|official|sarpanch|mukhiya|pradhan|neta|mla|vlogs?|memes?|status|lovers?)\b|मोर्चा|पार्टी|युवा|सेना|संघ|समिति|मुखिया|सरपंच|प्रधान|प्रत्याशी|उम्मीदवार|न्यूज', re.I)
piles = collections.defaultdict(set)
for r in raw: r['w'] = area(r['name']); piles[r['lat'], r['lon']].add(r['w'])
for r in raw:
    n = squash(r['name']); k = kind(n, r['kind'])
    why = ('no usable name' if len(re.sub(r'[^\w]', '', n)) < 3 else
           'village or area, not a place' if r['w'] in villages and k in ('', 'business', 'shop', 'food', 'grocery', 'hotel', 'park', 'hall', 'office', 'property dealer') or k in ('', 'business', 'park', 'shop') and AREA.fullmatch(n) else
           'group, person or party page' if k in ('', 'business', 'office') and PAGE.search(n) else 'type unknown' if not k else R.no_place(n, k, r['kind'], r['web'] == 'true' or r['conf'] >= .9) or ('agent, not an office' if k == 'insurance' and 'agent' in n.lower() else ''))
    if why: drop[why] += 1; continue
    P.append(dict(src='overture', id=r['id'], name=n, alt='', kind=k, lat=r['lat'], lon=r['lon'], phone=r['phone'] == 'true', web=r['web'] == 'true', hours=False, conf=r['conf'], same=r['same'], pile=len(piles[r['lat'], r['lon']]) >= 4, pin=r['pin'], town=area(r['town'])))
G = {'High School - General': 'school', 'High School - Girls': 'school', 'Higher Secondary School': 'school', 'Degree College': 'college', 'ITI': 'college', 'Bank': 'bank', 'Primary Health Centre': 'hospital', 'Community Health Centre': 'hospital', 'Bedded Hospital': 'hospital', 'Veterinary Hospital': 'animal hospital', 'Fuel Station': 'fuel', 'Panchayat Headquarter': 'panchayat', 'Block Headquarter': 'government office', 'Bus Stand': 'bus stop', 'Mandi (Notified)': 'market', 'Cold Storage': 'cold store'}
GEN = {'post office': 'Post Office', 'school': 'School', 'college': 'College', 'bank': 'Bank', 'hospital': 'Health Centre', 'animal hospital': 'Animal Hospital', 'fuel': 'Petrol Pump', 'panchayat': 'Panchayat Bhawan', 'government office': 'Block Office', 'bus stop': 'Bus Stand', 'market': 'Mandi', 'cold store': 'Cold Storage'}
if ST in ('west_bengal', 'maharashtra', 'karnataka', 'tamil_nadu', 'telangana', 'andhra_pradesh', 'kerala', 'gujarat', 'odisha', 'assam', 'chhattisgarh', 'goa', 'tripura', 'sikkim', 'arunachal_pradesh', 'puducherry', 'manipur'): GEN['panchayat'] = 'Gram Panchayat Office'
if gov:
    B = collections.defaultdict(list)
    for r in gov: B[r['District'], r['Block']].append((float(r['Lattitude']), float(r['Longitude'])))
    mid = {k: (statistics.median(a for a, _ in v), statistics.median(b for _, b in v)) for k, v in B.items()}
    ok = inside([float(r['Lattitude']) for r in gov], [float(r['Longitude']) for r in gov])
    DULL = KW | {str(i) for i in range(100)} | set(words('higher secondary bhawan bhavan ghar panchayat panchyat phc chc pump degree health bus stand block headquarter headquarters hq animal veterinary collage inter itner intermediate mediate hss pashu chikitsalaya cooperative'))
    for n0, (r, y) in enumerate(zip(gov, ok)):
        k = G.get(r['Facility Subcategory'].strip()); haat = r['Facility Subcategory'].startswith('GRaM') and re.search(r'\bha+ts?\b|bazaa?r|market', r['Facility Name'], re.I)
        if haat: k = 'market'
        if k == 'bank' and re.search(r'post ?office', r['Facility Name'], re.I): k = 'post office'
        if not k: drop['government: kind not needed'] += 1; continue
        la, lo = float(r['Lattitude']), float(r['Longitude']); m = mid[r['District'], r['Block']]
        if not y or math.hypot((la - m[0]) * 111, (lo - m[1]) * 100) > 25: drop['government: position far from its own block'] += 1; continue
        n = squash(r['Facility Name']); h = squash(r['Habitation Name']).title(); gen = 'Haat' if haat else GEN[k]; own = [w for w in words(n) if w not in DULL]
        if re.match(r'\d+ |^\W*$', n): own = []
        if k == 'panchayat' or not own and k != 'bank': n = f'{gen}, {h}'
        elif k != 'bank' and not (set(words(n)) & KW) and not re.search(gen.split()[0] + r'|v\w*d\w*l\w*y|sc\w*l\b|coll[ea]ge|inter|hosp|h\.?s\.?\b|phc|chc|pump|oil|petrol', n, re.I): n = f'{n} {gen}'
        P.append(dict(src='gov', id=f'g{n0}', name=n.title() if n.isupper() or n.islower() else n, alt='', kind=k, lat=la, lon=lo, phone=False, web=False, hours=False, conf=.7, same='', pin='', town=''))
log('places read', len(P), dict(drop))

# ---------- check 1: does each listing lie in the PIN code area, or at least the town, of its own address?
ZONES = {x[0] for x in PIN}; at = pin_of([p['lat'] for p in P], [p['lon'] for p in P]); local = collections.defaultdict(collections.Counter)
for p, a in zip(P, at):
    p['at'] = a; p['off'] = None
    if p['pin'] in PIN: p['off'] = 0. if a == p['pin'] else outside(p['pin'], p['lat'], p['lon'])
    elif p['pin'][:1].isdigit() and len(p['pin']) == 6 and p['pin'][0] not in ZONES: p['off'] = 1e6   # another part of India
    if p['src'] == 'overture' and p['town'] and p['off'] is not None and p['off'] <= 1000: local[a][p['town']] += 1
for a, e in PIN.items(): local[a][area(e['district'])] += 3
def town_ok(p):
    """is this town's name used by other listings that lie in the same PIN area? None: can't tell"""
    if not p['town'] or p['at'] not in PIN or p['town'] in ('india', LABEL.lower(), 'uttar pradesh'): return None
    return local[p['at']][p['town']] >= 3 or any(R.tok(p['town'], t) for t, n in local[p['at']].items() if n >= 3)
def lies(p):
    """2 = in its own PIN area, 1 = PIN disagrees or is missing, but the town fits, 0 = no way to tell, -1 = both wrong"""
    if p['off'] is not None and p['off'] <= 1000: return 2
    t = town_ok(p)
    if t: return 1
    if p['off'] is None: return 0 if t is None else -1
    return 1 if p['off'] <= 3000 else -1
for p in P: p['lies'] = lies(p) if p['src'] == 'overture' else 2
# Some lists put a place they can't find in the middle of its city, a few metres apart: branches of Mangalore and Dahanu lie together at
# one point of Mumbai. Such a spot shows itself: within 150 m there are 5 or more listings whose own PIN is far away, and few that fit.
I = [i for i, p in enumerate(P) if p['src'] == 'overture' and p['off'] is not None]
Q = xy([(P[i]['lat'], P[i]['lon']) for i in I]); bad = [k for k, i in enumerate(I) if P[i]['off'] > 3000]
A = [i for i, p in enumerate(P) if p['src'] == 'overture']; X = xy([(P[i]['lat'], P[i]['lon']) for i in A])
wrong = cKDTree(Q[bad]).query_ball_point(X, 150, return_length=True) if bad else np.zeros(len(A), int); every = cKDTree(Q).query_ball_point(X, 150, return_length=True)
for i, w, n in zip(A, wrong, every): P[i]['dump'] = bool(w >= 5 and w >= .4 * n)
# In a busy centre others hide it. There the middle itself is telling: within 25 m, 3 or more that belong at least 3 km away, or 2 that belong to two other PIN areas 10 km away
near = cKDTree(Q[bad]).query_ball_point(X, 25) if bad else []; close = cKDTree(Q).query_ball_point(X, 25, return_length=True); small = 0
for i, L, n in zip(A, near, close):
    if P[i]['dump'] or len(L) < 2: continue
    other = [P[I[bad[k]]] for k in L]; pinset = {p['pin'] for p in other if p['off'] > 10000}
    if len({p['pin'] for p in other}) >= 3 and len(L) >= .25 * n or len(pinset) >= 2 and len(L) >= .25 * n: P[i]['dump'] = True; small += 1
log('found by the closer look', small)
log('listings on a default spot', sum(P[i]['dump'] for i in A), 'of them with another address', sum(P[i]['dump'] and P[i]['lies'] < 2 for i in A))

BR = [(k, re.compile(p)) for k, p in [('gramin', r'gram[i]?n|garmin|grameen|gramya|grama bank|ग्रामीण|গ্রামীণ|aryavart|prathama|baroda u\.? ?p|\bubgb\b|\bdbgb\b'), ('sbi', r'state bank of|\bsbi\b'), ('pnb', r'punjab national|\bpnb\b|oriental bank|united bank of india'), ('central', r'central bank|\bcbi\b'), ('baroda', r'baroda|\bbob\b|vijaya bank|dena bank'), ('union', r'union bank|andhra bank|corporation bank'), ('psb', r'punjab (and|&|n) sind'), ('boi', r'bank of india|\bboi\b'), ('canara', r'canara|syndicate bank'), ('uco', r'\buco\b'), ('indian', r'indian bank|allahabad bank'), ('iob', r'indian overseas|\biob\b'),
  ('hdfc', r'hdfc'), ('icici', r'icici'), ('axis', r'\baxis'), ('bandhan', r'bandhan'), ('kotak', r'kotak'), ('idbi', r'idbi'), ('indus', r'indus'), ('mah', r'bank of maharashtra|\bbom\b'), ('saraswat', r'saraswat'), ('cosmos', r'cosmos'), ('svc', r'\bsvc\b|shamrao'), ('tjsb', r'\btjsb\b'), ('abhyudaya', r'abhyudaya'), ('federal', r'federal'), ('yes', r'\byes ?bank'), ('idfc', r'idfc'), ('rbl', r'\brbl\b|ratnakar'), ('dcb', r'\bdcb\b'), ('karnataka', r'karnataka bank'), ('sib', r'south indian'), ('kvb', r'karur|vysya'), ('cub', r'city union'), ('jk', r'jammu|j ?& ?k|\bjk ?bank|\bjkb\b'), ('nesfb', r'north ?east small'), ('csb', r'\bcsb\b|catholic syrian'), ('tmb', r'tamilnad\b|\btmb\b'), ('kerala', r'kerala (state co-? ?operative )?bank'), ('dhan', r'dhan ?la(x|ksh)mi'), ('hsbc', r'hsbc|hongkong'), ('sc', r'standard chartered'), ('citi', r'citi ?bank'), ('dbs', r'\bdbs\b|lakshmi vilas'), ('deutsche', r'deutsche'), ('au', r'\bau small|\bau bank'), ('ujjivan', r'ujjivan'), ('utkarsh', r'utkarsh'), ('jana', r'\bjana\b'), ('equitas', r'equitas'), ('esaf', r'esaf'), ('suryoday', r'suryoday'), ('unity', r'unity small'), ('shivalik', r'shivalik'), ('capital', r'capital small'), ('nainital', r'nainital')]]
def bank(n): n = n.lower(); return next((k for k, p in BR if p.search(n)), None)

# ---------- join: the same place listed twice, in one source or in two
top = list(range(len(P)))
def find(i):
    while top[i] != i: top[i] = top[top[i]]; i = top[i]
    return i
df = collections.Counter()
for p in P:
    p['w'] = (tuple(words(p['name'])), p['kind']); p['w2'] = (tuple(words(p['alt'])), p['kind']) if p['alt'] else None; df.update(set(p['w'][0]))
COMMON.update(w for w, n in df.items() if n > max(100, len(P) / 1300))
MONEY = R.MONEY; CHAIN = {'bank', 'atm', 'fuel', 'insurance', 'gas agency', 'panchayat'}
for p in P:
    p['bk'] = bank(p['name'] + ' ' + p['alt']) if p['kind'] in ('bank', 'atm') else None
    p['own'] = bool(set(p['w'][0]) - KW - PLACE); p['key'] = frozenset() if p['kind'] in MONEY else frozenset(w[:2] for w in p['w'][0] + (p['w2'][0] if p['w2'] else ()) if w not in KW)
why = collections.Counter(); pairs = []
def sim(a, b): return max(alike(a['w'], b['w']), alike(a['w2'], b['w']) if a['w2'] else 0, alike(a['w'], b['w2']) if b['w2'] else 0)
def join(i, j, reason, s=1):
    x, y = find(i), find(j)
    if x != y: top[x] = y; why[reason] += 1; pairs.append((reason, i, j, s))
size = collections.Counter(p['same'] for p in P if p['same']); by = collections.defaultdict(list)
for i, p in enumerate(P):
    if p['same'] and size[p['same']] <= 12: by[p['same']].append(i)
for L in by.values():
    for a in range(len(L)):
        for b in range(a):
            p, q = P[L[a]], P[L[b]]
            if not fits(p['kind'], q['kind']): continue
            s, d = sim(p, q), far(p, q)
            # far apart: only when the address has the same PIN too, or it could be a shop's second branch
            if p['bk'] != q['bk'] and p['bk'] and q['bk']: continue
            if s >= .8 and (d < 150 or s >= .95 and d < 700 or d < 15000 and s >= .95 and p['pin'] and p['pin'] == q['pin']): join(L[a], L[b], 'same phone and name', s)
MALL = re.compile(r'\bmall\b', re.I)
def test(i, j):
    p, q = P[i], P[j]
    if p['key'] and q['key'] and not p['key'] & q['key'] or not fits(p['kind'], q['kind']): return
    d = far(p, q); lim = max(FAR.get(p['kind'], 250), FAR.get(q['kind'], 250))
    if d > lim: return
    if not p['name'] or not q['name']:   # an unnamed map point beside a named place of the same kind
        if p['kind'] == q['kind'] and p['src'] != q['src'] and d <= 25 and p['kind'] in ('atm', 'fuel', 'bank'): join(i, j, 'unnamed point beside a named one')
        return
    if d > 60 and p['src'] == q['src'] == 'osm' or p['bk'] != q['bk']: return
    if p['same'] and q['same'] and p['same'] != q['same'] and d > 120 and p['kind'] not in ('school', 'college', 'temple') and p['w'] != q['w']: return
    s = sim(p, q)
    if p['kind'] != q['kind'] and p['kind'] in R.SHOPS and q['kind'] in R.SHOPS and not {p['kind'], q['kind']} & {'business', 'shop', 'office'} and s < 1 and len(set(p['w'][0]) & set(q['w'][0]) - KW) < 2: return   # Garg Jewellers is not Garg General Store
    if p['kind'] != q['kind'] and bool(MALL.search(p['name'])) != bool(MALL.search(q['name'])): return   # a shop in a mall is not the mall
    need = .8 if d < 60 else .88 if d < 300 else .94
    if p['kind'] in CHAIN and not (p['own'] or q['own']): need = .8 if d < 80 else 2
    if p['src'] == q['src'] and s < 1 and p['kind'] not in MONEY and (s < .9 or p['kind'] != q['kind'] or s == .9 and d > 60): return
    if s >= need: join(i, j, 'near, with the same name', s)
def sweep(I, cell):
    grid = collections.defaultdict(list)
    for i in I: grid[int(P[i]['lat'] / cell), int(P[i]['lon'] / cell)].append(i)
    for (y, x), L in grid.items():
        near = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for j in grid.get((y + a, x + b), ())]
        for i in L:
            for j in near:
                if j < i: test(i, j)
sweep(range(len(P)), .0036); log('near joins', dict(why))
for ks in ({'school', 'college', 'coaching'}, {'hospital', 'clinic', 'lab', 'medicine shop'}, {'post office'}, {'railway station'}, {'metro station'}, {'police', 'panchayat', 'government office'}, {'cinema'}): sweep([i for i, p in enumerate(P) if p['kind'] in ks], .0135)
log('all joins', dict(why)); groups = collections.defaultdict(list)
for i in range(len(P)): groups[find(i)].append(i)

# ---------- one entry for each place, with the best position
NUMBER = re.compile(r'\(?(?:\+?91[\s-]?)?(?<!\d)[6-9]\d{4}[\s-]?\d{5}(?!\d)\)?')   # some owners type their phone number into the name
out = []; rank = {'osm': 0, 'overture': 1, 'gov': 2}
for L in groups.values():
    L = [P[i] for i in L]; named = [p for p in L if p['name']]; best = min(named, key=lambda p: (rank[p['src']], -p['conf'])) if named else L[0]; srcs = {p['src'] for p in L}
    spot = min(L, key=lambda p: (p['src'] != 'osm', p.get('dump', False), p['lies'] < 1, p.get('pile', False), p['src'] == 'gov', -p['lies'], -p['conf']))
    good = [p for p in L if p['lies'] > 0] or L; spread = max(far(spot, p) for p in good)
    k = best['kind'] if best['kind'] != 'business' else next((p['kind'] for p in L if p['kind'] != 'business'), 'business'); c = 0 if k == 'airport' else max(p['conf'] for p in L)
    out.append(dict(id=best['id'], name=NUMBER.sub('', best['name']).strip(' -|,:/') or best['name'], hindi=next((p['alt'] for p in L if p['alt']), ''), kind=k, lat=spot['lat'], lon=spot['lon'], trust='high' if len(srcs) > 1 or srcs == {'osm'} else 'good' if srcs == {'gov'} or c >= .77 else 'low', spot='', why='',
        phone=int(any(p['phone'] for p in L)), web=int(any(p['web'] for p in L)), hours=int(any(p['hours'] for p in L)), sources='+'.join(sorted(srcs)), listed=len(L), _s=srcs, _spread=spread, _lies=spot['lies'], _off=spot['off'], _pile=spot.get('pile', False), _dump=spot.get('dump', False), _at=spot['at'], _c=c,
        _all=[p['id'] for p in L if p['src'] == 'overture'], _osm=next((p['id'] for p in L if p['src'] == 'osm'), ''), _two=any(far(spot, p) <= 300 for p in L if p['src'] != spot['src'])))

# ---------- check 2: official lists. A place near its official position has a proven spot
def gp(b): o = 8 + {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(b[3] >> 1) & 7]; return struct.unpack(('<' if b[o] == 1 else '>') + 'dd', b[o + 5:o + 21])[::-1]
box = lambda la, lo: S - .05 < la < N + .05 and W - .05 < lo < E + .05
db = sqlite3.connect(f'{DATA}/geo/bank-branches.gpkg'); BK = [(*gp(g), bank(b)) for g, b in db.execute('select geom,bank from bank_branches')]; BK = [b for b in BK if box(b[0], b[1])]
db = sqlite3.connect(f'{DATA}/geo/post-offices.gpkg'); OFF = {y for x in 'post office po so bo ho branch sub head dak ghar'.split() for y in words(x)}
pk = lambda n: ''.join(w for w in words(re.sub(r'\b[BSH]\.? ?O\b\.?', '', n)) if w not in OFF)
PO = [(*gp(g), pk(o)) for g, o in db.execute('select geom,office from post_offices')]; PO = [p for p in PO if box(p[0], p[1])]
DIR = collections.defaultdict(set)
for r in csv.DictReader(open(f'{DATA}/chk/All-India-Pincode-Directory/all-india-pincode-html-csv.csv', encoding='utf8', errors='replace')):
    if r['pincode'] in PIN: DIR[r['pincode']].add(pk(r['officename']))
SG = KW | set(words('government govt aided unaided senior secondary sr sec higher lower upper elementary convent english medium basic composite parishad zp municipal union uttar purva madhyamik ucch uchch prathmik prathamik kanya balika residential play international global model central new vidhyalay vidhyalaya vidyalay'))
sk = lambda n: frozenset(w for w in words(n) if len(w) >= 4 and w not in SG and not w.isdigit())
SC = []
for r in csv.DictReader(io.TextIOWrapper(zipfile.ZipFile(f'{DATA}/geo/udise_schools/data/udise_schools.zip').open('udise_schools.csv'), 'utf8', errors='replace')):
    try: la, lo = float(r['lat']), float(r['lon'])
    except (ValueError, TypeError): continue
    if box(la, lo): SC.append((la, lo, sk(r['schname'])))
rep['official lists used for checking'] = {'bank branches': len(BK), 'post offices': len(PO), 'schools': len(SC)}; log(rep['official lists used for checking'])
def pairs_near(L, T, reach, same, k):
    """every (distance, i, j) where our place i and official entry j are the same by name"""
    if not L or not T: return []
    d, j = cKDTree(xy(T)).query(xy([(r['lat'], r['lon']) for r in L]), k=min(k, len(T)), distance_upper_bound=reach)
    return sorted((dd, i, jj) for i in range(len(L)) for dd, jj in zip(d[i], j[i]) if jj < len(T) and same(L[i], T[jj]))
D = lambda r: r.setdefault('_d', None)
# banks: one official branch can prove only one of our entries, so repeats show up
L = [r for r in out if r['kind'] == 'bank']; name = [bank(r['name']) for r in L]
for r, b in zip(L, name): r['_b'] = b
used, free = set(), {}
for d, i, j in pairs_near(L, BK, 3000, lambda r, t: r['_b'] and r['_b'] == t[2], 300):
    if i in free: continue
    if j in used: continue
    used.add(j); free[i] = d
near_any = cKDTree(xy(BK)).query(xy([(r['lat'], r['lon']) for r in L]))[0] if L and BK else []
for i, r in enumerate(L):
    r['_bank'] = 'proven' if free.get(i, 9e9) <= 300 or not r['_b'] and near_any[i] <= 150 else 'near' if i in free else 'none' if r['_b'] else 'unnamed'
L = [r for r in out if r['kind'] == 'post office']
for r in L: r['_k'] = pk(r['name'])
for d, i, j in pairs_near(L, PO, 3000, lambda r, t: len(r['_k']) >= 3 and R.tok(r['_k'], t[2]), 40): L[i].setdefault('_post', d)
for r in L: r['_dir'] = len(r['_k']) >= 3 and any(R.tok(r['_k'], o) for o in DIR.get(r['_at'], ()))
L = [r for r in out if r['kind'] == 'school']
for r in L: r['_k'] = sk(r['name'])
for d, i, j in pairs_near(L, SC, 1000, lambda r, t: len(r['_k'] & t[2]) >= 2 or bool(r['_k']) and r['_k'] == t[2] and len(max(r['_k'], key=len)) >= 5, 60): L[i].setdefault('_school', d)

# ---------- the verdict: exact spot, survey, approximate, or hold back
def judge(r):
    osm, b = 'osm' in r['_s'], r.get('_bank')
    if osm: return 'exact', 'mapped by a person'
    if r['_dump']: return ('approximate', 'in its own PIN area') if r['_lies'] == 2 and b != 'none' else ('hold', 'on the default spot of its city')
    # measured on 25 Dec 2026 in Gujarat and Karnataka: of banks whose own address is over 10 km away in another town, 4 in 10 are within
    # 1 km of a branch of that bank; of those in their own PIN area, 8 in 10
    if r['_lies'] < 0 and (r['_off'] or 0) > 10000 and r['_s'] == {'overture'}: return 'hold', 'address says somewhere else'
    if b == 'proven' or r.get('_post', 9e9) <= 300 or r.get('_school', 9e9) <= 300: return 'exact', 'official list has it here'
    if b == 'none': return 'hold', 'no free official branch of this bank within 3 km' + (': may be a small service point' if 'gov' in r['_s'] else '')
    if r['_two']: return 'exact', 'two sources agree'
    if r['_s'] == {'gov'}: return 'survey', 'government field survey'
    if r['kind'] in ('railway station', 'metro station'): return 'hold', 'not on the railway map'
    if r['_spread'] > 1500: return 'hold', 'its listings disagree'
    # measured on 24 Dec 2026: banks and pumps whose PIN disagrees are still mostly in the right spot, because the PIN is what's wrong.
    # Hotels and hospitals whose address disagrees are found in OpenStreetMap over ten times less often, so those are held back
    if b == 'near': return 'approximate', 'official branch within 3 km'
    if r['kind'] in ('atm', 'fuel'): return 'approximate', 'in its own PIN area' if r['_lies'] == 2 else "from the company's own list, address unclear"
    if r['_lies'] < 0: return 'hold', 'address says somewhere else'
    if r['_lies'] == 2: return 'approximate', 'in its own PIN area'
    return 'rough', 'only the town fits' if r['_lies'] == 1 else 'no address to check it with'
SURE = {'school', 'hospital', 'park'}   # measured: here a low Overture score doesn't mean a worse place
for r in out:
    r['spot'], r['why'] = judge(r)
    if r['trust'] == 'low' and (r.get('_bank') == 'proven' or r.get('_post', 9e9) <= 1000 or r.get('_dir') or r.get('_school', 9e9) <= 1000 or r['kind'] in SURE and r['_lies'] == 2 and r['_c'] >= .5): r['trust'] = 'good'; rep['raised by an official list'] = rep.get('raised by an official list', 0) + 1
out.sort(key=lambda r: (r['kind'], r['name'])); show = [r for r in out if r['trust'] != 'low' and r['spot'] in ('exact', 'survey', 'approximate') and r['name']]
T = lambda k, L: dict(collections.Counter(r[k] for r in L).most_common())
rep.update({'left out': dict(drop), 'joined': dict(why), 'places': len(out), 'trust': T('trust', out), 'held back (trusted, but spot in doubt)': T('why', [r for r in out if r['spot'] == 'hold' and r['trust'] != 'low']),
  'rough (trusted, for search only)': T('why', [r for r in out if r['spot'] == 'rough' and r['trust'] != 'low']), 'READY TO SHOW': len(show), 'ready: spot': T('spot', show), 'ready: why': T('why', show), 'ready with phone': sum(r['phone'] for r in show), 'ready: sources': T('sources', show), 'ready: kinds': T('kind', show)})
cols = [c for c in out[0] if c[0] != '_']
with gzip.open(f'{HERE}/{ST}.csv.gz', 'wt', newline='') as f: w = csv.DictWriter(f, cols, extrasaction='ignore'); w.writeheader(); w.writerows(out)
with gzip.open(f'{HERE}/{ST}.members.csv.gz', 'wt', newline='') as f:   # which listings each shown place was made from
    w = csv.writer(f); w.writerow(['id', 'overture', 'osm']); w.writerows((r['id'], i, r['_osm']) for r in out if r['trust'] != 'low' and r['spot'] in ('exact', 'survey', 'approximate') for i in r['_all'])
json.dump(rep, open(f'{HERE}/{ST}.json', 'w'), indent=1, ensure_ascii=False); log('ready', len(show), 'of', len(out))
if os.environ.get('KEEP'):
    import pickle; pickle.dump(dict(P=P, out=out, pairs=pairs, rep=rep, BK=BK, SC=len(SC)), open(f'{os.environ["KEEP"]}/{ST}.pkl', 'wb'))
