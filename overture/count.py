"""How many places does Overture Maps have in India, how full are they, and how many are new to Disha?"""
import collections, csv, difflib, glob, json, math, re, sys, unicodedata, urllib.request
import duckdb

BUCKET = 'https://overturemaps-us-west-2.s3.amazonaws.com/'
xml = urllib.request.urlopen(BUCKET + '?list-type=2&prefix=release/&delimiter=/').read().decode()
release = sorted(re.findall(r'<Prefix>release/(\d{4}-\d\d-\d\d\.\d+)/</Prefix>', xml))[-1]
db = duckdb.connect()
db.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'; SET preserve_insertion_order=false;")
src = f"read_parquet('s3://overturemaps-us-west-2/release/{release}/theme=places/type=place/*', hive_partitioning=1)"
cols = [r[0] for r in db.execute(f'DESCRIBE SELECT * FROM {src}').fetchall()]
print(release, cols)
kind = 'basic_category' if 'basic_category' in cols else 'categories.primary'
status = 'operating_status' if 'operating_status' in cols else 'NULL'
rows = db.execute(f"""SELECT id, names.primary, {kind}, confidence, (bbox.ymin+bbox.ymax)/2, (bbox.xmin+bbox.xmax)/2,
  coalesce(len(phones),0)>0, coalesce(len(websites),0)>0, coalesce(len(socials),0)>0, {status}, sources[1].dataset,
  addresses[1].freeform IS NOT NULL
  FROM {src} WHERE bbox.xmin BETWEEN 68 AND 97.5 AND bbox.ymin BETWEEN 6 AND 37.5 AND addresses[1].country='IN'""").fetchall()
print(len(rows))
ID, NAME, KIND, CONF, LAT, LON, PHONE, WEB, SOCIAL, STATUS, SOURCE, ADDR = range(12)

BOXES = {  # west, south, east, north: the same boxes as in the research report
  'Bihar (box)': (83.3, 24.3, 88.3, 27.5), 'Patna city': (85.02, 25.55, 85.28, 25.66), 'Danapur': (85.0, 25.6, 85.08, 25.66),
  'Sonepur 5 km': (85.12, 25.655, 85.22, 25.745), 'Sakra 10 km': (85.46, 25.9, 85.66, 26.08),
  'Madhya Pradesh (box)': (74, 21.1, 82.8, 26.9), 'Indore': (75.75, 22.62, 75.98, 22.83), 'Bengaluru': (77.46, 12.83, 77.78, 13.14)}

disha = {}
for f in glob.glob(sys.argv[1] + '/*/*.json'):
    if '/alerts/' in f: continue
    k = f.split('/')[-2]
    for i, la, lo, t in json.load(open(f))['p']: disha.setdefault(i, (la, lo, t, set()))[3].add(k)

DROP = set('the and of in at near shri shree sri baba mandir temple masjid hotel restaurant store stores shop pvt ltd limited private india'.split())
def words(s):
    s = unicodedata.normalize('NFKD', s or '').lower()
    for a, b in (('sh', 's'), ('ph', 'f'), ('w', 'v'), ('ee', 'i'), ('oo', 'u'), ('aa', 'a')): s = s.replace(a, b)
    w = re.findall(r'[^\W_]+', s)
    return ' '.join([x for x in w if x not in DROP] or w)
def alike(a, b):
    if not a or not b: return 0
    if a == b: return 1
    A, B = set(a.split()), set(b.split())
    if min(len(A), len(B)) >= 2 and (A <= B or B <= A): return .9
    return difflib.SequenceMatcher(None, a, b).ratio()
def metres(a, b, c, d): return math.hypot((a - c) * 111320, (b - d) * 111320 * math.cos(math.radians(a)))
CELL = .002
grid = collections.defaultdict(list)
for i, (la, lo, t, k) in disha.items():
    n = words(t.get('name:en') or t.get('name'))
    if n: grid[int(la / CELL), int(lo / CELL)].append((la, lo, n, i))
def twin(r):
    n = words(r[NAME]); best = None
    y, x = int(r[LAT] / CELL), int(r[LON] / CELL)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for la, lo, m, d in grid.get((y + i, x + j), ()):
                if metres(r[LAT], r[LON], la, lo) <= 200 and alike(n, m) >= .82: best = d
    return best

def full(L):
    n = len(L) or 1
    p = lambda f: round(100 * sum(map(f, L)) / n, 1)
    return {'places': len(L), 'phone%': p(lambda r: r[PHONE]), 'website%': p(lambda r: r[WEB]), 'social%': p(lambda r: r[SOCIAL]), 'address%': p(lambda r: r[ADDR]),
            'confidence>=0.5': sum(r[CONF] >= .5 for r in L), 'confidence>=0.77': sum(r[CONF] >= .77 for r in L)}
def inside(b): return [r for r in rows if b[0] <= r[LON] <= b[2] and b[1] <= r[LAT] <= b[3]]
out = {'release': release, 'India': full(rows), 'sources': collections.Counter(r[SOURCE] for r in rows).most_common(),
       'status': collections.Counter(str(r[STATUS]) for r in rows).most_common(), 'kinds': collections.Counter(str(r[KIND]) for r in rows).most_common(40), 'areas': {}}
for name, b in BOXES.items():
    L = inside(b); a = out['areas'][name] = full(L)
    good = [r for r in L if r[CONF] >= .5]
    pairs = [(r, twin(r)) for r in good]
    old = {d for _, d in pairs if d}
    seen = collections.Counter((words(r[NAME]), round(r[LAT], 3), round(r[LON], 3)) for r in good)
    here = [i for i, v in disha.items() if b[0] <= v[1] <= b[2] and b[1] <= v[0] <= b[3]]
    nophone = {i for i in here if not any(disha[i][2].get(k) for k in ('phone', 'contact:phone', 'contact:mobile'))}
    a.update({'disha now': len(here), 'good and already in Disha': sum(1 for _, d in pairs if d), 'good and new to Disha': sum(1 for _, d in pairs if not d),
      'likely repeats among good': sum(v - 1 for v in seen.values()), 'Disha places that would gain a phone': len({d for r, d in pairs if d and r[PHONE]} & nophone),
      'kinds': collections.Counter(str(r[KIND]) for r in good).most_common(15)})
json.dump(out, open('overture/result.json', 'w'), indent=1, ensure_ascii=False)
with open('overture/sample.csv', 'w', newline='') as f:  # to judge the quality by eye; no phone numbers
    w = csv.writer(f); w.writerow('area name kind confidence lat lon phone website social status source disha'.split())
    for a in ('Sonepur 5 km', 'Sakra 10 km', 'Danapur'):
        for r in sorted(inside(BOXES[a]), key=lambda r: -r[CONF])[:400]:
            d = twin(r)
            w.writerow([a, r[NAME], r[KIND], round(r[CONF], 2), round(r[LAT], 5), round(r[LON], 5), int(r[PHONE]), int(r[WEB]), int(r[SOCIAL]), r[STATUS], r[SOURCE], disha[d][2].get('name') if d else ''])
