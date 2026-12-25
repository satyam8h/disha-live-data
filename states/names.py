"""Finding a place by its name from anywhere in India, without a server: a dictionary of all names, cut into small files.
Usage: names.py <folder with the places, as tiles.py wrote them> <towns.tsv.gz of places/towns.sh>. Writes names/ into that folder:
  index.json      common: words that are in too many names to list; first and firstTown: the first key of every file; districts: [name, state]
  p/<n>.json.gz   { key: "name \\t lat \\t lon \\t district \\n ..." }  places. A key is a word as fold.py writes it, or two common words of a name that has no other
  t/<n>.json.gz   { key: "name \\t lat \\t lon \\t district \\t kind \\t people \\t block \\t other name \\n ..." }  cities, towns and villages, by their whole name; the other name is there under a key that comes from it (Bangalore for Bengaluru)
lat and lon are 1/100000 degree. The rest of a place is in the file of its square: the name, lat and lon find it there."""
import collections, glob, gzip, itertools, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fold import keys, roman, INDIAN
FROM, TOWNS = sys.argv[1:3]; OUT = FROM + '/names'; CAP, SIZE = 3000, 90000
KINDS = {'city': 0, 'town': 1, 'municipality': 1, 'suburb': 2, 'village': 3, 'quarter': 4, 'neighbourhood': 4, 'hamlet': 5, 'locality': 6, 'habitation': 5}
os.makedirs(OUT + '/p', exist_ok=True); os.makedirs(OUT + '/t', exist_ok=True)
i5 = lambda v: round(float(v) * 100000)

towns = collections.defaultdict(list); districts = {}; near = collections.defaultdict(list); n = 0
for l in gzip.open(TOWNS, 'rt', encoding='utf-8'):
    if l.count('\t') != 8: continue
    kind, name, others, la, lo, d, s, people, block = l.rstrip('\n').split('\t'); la, lo = float(la), float(lo); n += 1
    d = districts.setdefault((d, s), len(districts)); near[math.floor(la * 10), math.floor(lo * 10)].append((la, lo, d))
    said = {}
    for x in [name, *filter(None, others.split('|'))]: said.setdefault(' '.join(keys(x)), x)
    said.pop('', None)
    for k, x in said.items(): towns[k].append((KINDS.get(kind, 6), -int(people or 0), f"{name}\t{i5(la)}\t{i5(lo)}\t{d}\t{KINDS.get(kind, 6)}\t{people}\t{block}" + (f'\t{x}' if x != name else '')))
print('settlements', n, 'names', len(towns), 'districts', len(districts))
def district(la, lo):
    x, y = math.floor(la * 10), math.floor(lo * 10); c = math.cos(math.radians(la))
    for r in (1, 3, 8):
        L = [((a - la) ** 2 + ((b - lo) * c) ** 2, d) for i in range(-r, r + 1) for j in range(-r, r + 1) for a, b, d in near.get((x + i, y + j), ())]
        if L: return min(L)[1]
    return ''

P = []; df = collections.Counter()
for f in sorted(glob.glob(FROM + '/all/*.json.gz')):
    for p in json.loads(gzip.open(f).read())['p']:
        w = {*keys(p[3]['name']), *keys(p[3].get('name:hi', ''))}; df.update(w); P.append((w, p[3]['name'], i5(p[1]), i5(p[2]), district(p[1], p[2])))
common = {k for k, v in df.items() if v > CAP}
print('places', len(P), 'words', len(df), 'common', len(common))
posts = collections.defaultdict(list); pairs = collections.Counter(); left = []
for p in P:
    for k in (rare := p[0] - common): posts[k].append(p)
    if not rare: left.append(p); pairs.update(itertools.combinations(sorted(p[0], key=lambda k: (df[k], k))[:6], 2))
lost = 0
for p in left:
    K = [q for q in itertools.combinations(sorted(p[0], key=lambda k: (df[k], k))[:6], 2) if pairs[q] <= CAP]
    for q in K: posts[' '.join(sorted(q))].append(p)
    lost += not K
print('places with common words only', len(left), 'of them found near by only', lost, 'entries', sum(map(len, posts.values())))

def write(folder, table):
    """The keys in order, as many to a file as fit"""
    first, now, size, total = [], {}, 0, 0
    def out():
        nonlocal total
        z = gzip.compress(json.dumps(now, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0); total += len(z); sizes.append(len(z)); open(f'{OUT}/{folder}/{len(first) - 1}.json.gz', 'wb').write(z)
    sizes = []
    for k in sorted(table):
        v = table[k]; b = len(v.encode())
        if not now or size + b > SIZE:
            if now: out()
            first.append(k); now, size = {}, 0
        now[k] = v; size += b + len(k) + 6
    out(); sizes.sort(); print(folder, 'files', len(first), 'packed MB', round(total / 1e6, 1), 'median kB', sizes[len(sizes) // 2] / 1000, 'biggest kB', sizes[-1] / 1000)
    return first
p = write('p', {k: '\n'.join(f'{q[1]}\t{q[2]}\t{q[3]}\t{q[4]}' for q in sorted(v, key=lambda q: q[2:4])) for k, v in posts.items()})
t = write('t', {k: '\n'.join(x[2] for x in sorted(set(v))) for k, v in towns.items()})
assert len(P) > 1500000 and n > 900000
json.dump({'v': 1, 'built': os.environ.get('BUILT', ''), 'common': ' '.join(sorted(common)), 'first': '\n'.join(p), 'firstTown': '\n'.join(t), 'districts': [list(k) for k in districts]}, open(OUT + '/index.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('index kB', os.path.getsize(OUT + '/index.json') / 1000)
