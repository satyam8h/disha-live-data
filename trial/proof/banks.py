"""Do our banks have a branch in the official list, in the same place? With a shuffled control."""
import collections, csv, gzip, random, re, sys, os
sys.path.insert(0, os.path.dirname(__file__) + '/..'); import merge
B = [('State Bank', r'state bank of india|\bsbi\b'), ('PNB', r'punjab national|\bpnb\b'), ('Bank of India', r'(?<!central )(?<!state )(?<!union )bank of india|\bboi\b'), ('Central Bank', r'central bank|\bcbi\b'), ('Bank of Baroda', r'baroda|\bbob\b'), ('Canara', r'canara'), ('UCO', r'\buco\b'), ('Union Bank', r'union bank'), ('Indian Bank', r'indian bank|allahabad bank'), ('Indian Overseas', r'overseas'), ('HDFC', r'hdfc'), ('ICICI', r'icici'), ('Axis', r'axis'), ('Bandhan', r'bandhan'), ('Kotak', r'kotak'), ('IDBI', r'idbi'), ('IndusInd', r'indus'), ('Maharashtra', r'maharashtra'), ('Gramin', r'gramin|gramin|\bubgb\b|\bdbgb\b|garmin'), ('Ujjivan', r'ujjivan'), ('Utkarsh', r'utkarsh'), ('Jana', r'\bjana\b'), ('AU', r'\bau small')]
def bank(n):
    n = n.lower()
    if re.search(r'gramin|garmin', n): return 'Gramin'
    return next((k for k, p in B if re.search(p, n)), None)
I = list(csv.DictReader(open('trial/proof/ifsc-bihar.csv')))
L = collections.defaultdict(list)
def bag(s): return {w for w in merge.words(s) if len(w) >= 4 and w not in merge.KW}
for r in I:
    k = bank(r['bank'])
    if k: L[k].append((bag(' '.join((r['branch'], r['centre'], r['city'], r['address']))), set(re.findall(r'\b8\d{5}\b', r['address'].replace(' ', '') if False else r['address'])), bag(r['district'])))
raw = {r['id']: r for r in csv.DictReader(gzip.open('trial/overture.csv.gz', 'rt'))}
gov = list(csv.DictReader(open('/tmp/dl/gov/rural-facilities-pmgsy/pmgsy_facilities_bihar.csv')))
O = [r for r in csv.DictReader(gzip.open('trial/bihar.csv.gz', 'rt')) if r['kind'] == 'bank']
def where(r):
    if r['id'] in raw: q = raw[r['id']]; return bag(q['town']) , q['pin']
    if r['id'][0] == 'g': g = gov[int(r['id'][1:])]; return bag(g['Habitation Name'] + ' ' + g['Block']), ''
    return set(), ''
def ok(k, w, pin): return any((pin and pin in p) or any(merge.tok(a, b) for a in w for b in t) for t, p, d in L[k])
out = collections.defaultdict(collections.Counter); X = []
for r in O:
    k = bank(r['name']); w, pin = where(r); g = ('trusted' if r['trust'] != 'low' else 'weak') + (' gov' if r['id'][0] == 'g' else ' overture' if r['id'] in raw else ' osm')
    out[g]['all'] += 1
    if not k: out[g]['bank not named or not in list'] += 1; continue
    if not w and not pin: out[g]['no locality'] += 1; continue
    X.append((g, k, w, pin, r))
random.seed(3); P = [x[2:4] for x in X]; Q = P[:]; random.shuffle(Q)
for (g, k, w, pin, r), (w2, p2) in zip(X, Q):
    out[g]['tested'] += 1; out[g]['branch in same place'] += ok(k, w, pin); out[g]['control (another place)'] += ok(k, w2, p2)
for g, c in sorted(out.items()): print(g, dict(c))
print('\nbank: official branches | ours trusted')
T = collections.Counter(bank(r['name']) for r in O if r['trust'] != 'low' and r['spot'] == 'ok')
for k, _ in B: print(k, len(L[k]), T[k])
print('total named', sum(len(v) for v in L.values()), sum(v for k, v in T.items() if k), 'unnamed', T[None])
random.seed(5); print([(r['name'], sorted(w), pin) for g, k, w, pin, r in random.sample([x for x in X if x[0].startswith('trusted') and not ok(*x[1:4])], 20)])
S = {r['id']: r for r in csv.DictReader(open('trial/proof/sites.csv'))}; A = {r['id']: r for r in csv.DictReader(gzip.open('trial/bihar.csv.gz', 'rt'))}
G = collections.defaultdict(collections.Counter); chain = collections.Counter(r['site'] for r in S.values())
for i, s in S.items():
    n = float(s['name'] or 0); v = ('phone matches' if s['phone'] == '1' else 'name and town match' if n >= .6 and s['town'] == '1' else 'opened, no clear match') if s['result'] == 'opened' else 'site address gone' if 'gaierror' in s['result'] else 'page missing' if '404' in s['result'] else 'could not check'
    for g in ('all', 'chain site' if chain[s['site']] > 1 else 'single site', A[i]['kind']): G[g][v] += 1
for g, c in sorted(G.items(), key=lambda x: -sum(x[1].values()))[:16]: print(g, sum(c.values()), dict(c))
