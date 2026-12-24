"""Last step of the Bihar trial: use the outside proof. Nothing is deleted; doubtful places become low trust.
1 banks: never more branches of one bank in a PIN code area than the official list has. 2 post offices: raise the ones in India Post's directory for that area. 3 types.
Usage: finish.py <all-india-pincode csv>"""
import collections, csv, difflib, gzip, json, math, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/proof']
import merge
B = [('SBI', r'state bank of india|\bsbi\b'), ('PNB', r'punjab national|\bpnb\b'), ('Central', r'central bank|\bcbi\b'), ('Baroda', r'baroda|\bbob\b'), ('Union', r'union bank'), ('BOI', r'bank of india|\bboi\b'), ('Canara', r'canara'), ('UCO', r'\buco\b'), ('Indian', r'indian bank|allahabad bank'), ('IOB', r'overseas'), ('HDFC', r'hdfc'), ('ICICI', r'icici'), ('Axis', r'axis'), ('Bandhan', r'bandhan'), ('Kotak', r'kotak'), ('IDBI', r'idbi'), ('IndusInd', r'indus'), ('Maharashtra', r'maharashtra'), ('Ujjivan', r'ujjivan'), ('Utkarsh', r'utkarsh'), ('AU', r'\bau small')]
def bank(n):
    n = n.lower(); return None if re.search(r'gramin|garmin', n) else next((k for k, p in B if re.search(p, n)), None)
O = [r for r in csv.DictReader(gzip.open(HERE + '/bihar.csv.gz', 'rt'))]
raw = {r['id']: r for r in csv.DictReader(gzip.open(HERE + '/overture.csv.gz', 'rt'))}
grid = collections.defaultdict(list)
for r in raw.values():
    if re.fullmatch(r'8[0-5]\d{4}', r['pin']): grid[int(float(r['lat']) / .03), int(float(r['lon']) / .03)].append((float(r['lat']), float(r['lon']), r['pin'], r['id']))
def around(la, lo, but=None, n=9):
    c = [(math.hypot(a - la, b - lo), p) for y in (-1, 0, 1) for x in (-1, 0, 1) for a, b, p, i in grid.get((int(la / .03) + y, int(lo / .03) + x), ()) if i != but]
    c = collections.Counter(p for _, p in sorted(c)[:n]).most_common(1); return c[0][0] if c else ''
def pin(r):
    p = raw.get(r['id'], {}).get('pin', ''); return p if re.fullmatch(r'8[0-5]\d{4}', p) else around(float(r['lat']), float(r['lon']))
random.seed(1); T = random.sample([r for r in raw.values() if re.fullmatch(r'8[0-5]\d{4}', r['pin'])], 1500)
g = [(around(float(r['lat']), float(r['lon']), r['id']), r['pin']) for r in T]
rep = {'PIN guessed from neighbours: exact %': round(sum(a == b for a, b in g) / 15, 1), 'first three digits %': round(sum(a[:3] == b[:3] for a, b in g) / 15, 1)}
fine = lambda r: r['trust'] != 'low' and r['spot'] == 'ok'
for r in O: r['note'] = ''
# 1 banks, by district: the list always gives one, and not always a PIN
gov = list(csv.DictReader(open(sys.argv[2]))); H = collections.defaultdict(list)
for r in gov: H[int(float(r['Lattitude']) / .06), int(float(r['Longitude']) / .06)].append((float(r['Lattitude']), float(r['Longitude']), r['District']))
def district(r):
    la, lo = float(r['lat']), float(r['lon']); c = sorted((math.hypot(a - la, b - lo), d) for y in (-1, 0, 1) for x in (-1, 0, 1) for a, b, d in H.get((int(la / .06) + y, int(lo / .06) + x), ()))[:7]
    return collections.Counter(d for _, d in c).most_common(1)[0][0] if c else ''
DN = sorted({r['District'] for r in gov}); flat = lambda s: re.sub(r'[^a-z]', '', s.lower())
ALSO = {'purnea': 'purnia', 'kaimur': 'kaimurbhabhua', 'bhabua': 'kaimurbhabhua', 'saran': 'chaprasaran', 'chapra': 'chaprasaran', 'chhapra': 'chaprasaran', 'motihari': 'eastchamparan', 'purbichamparan': 'eastchamparan', 'purbachamparan': 'eastchamparan', 'champaraneast': 'eastchamparan', 'pashchimchamparan': 'westchamparan', 'paschimchamparan': 'westchamparan', 'pashchimichamparan': 'westchamparan', 'bettiah': 'westchamparan', 'champaranwest': 'westchamparan', 'hajipur': 'vaishali', 'biharsharif': 'nalanda', 'arrah': 'bhojpur', 'ara': 'bhojpur', 'sasaram': 'rohtas', 'gayaji': 'gaya', 'danapur': 'patna'}
FD = {flat(d): d for d in DN}
def dname(s):
    f = flat(s); f = ALSO.get(f, f)
    if f in FD: return FD[f]
    m = difflib.get_close_matches(f, list(FD), 1, .8); return FD[m[0]] if m else None
_b = collections.defaultdict(set)
for r in gov: _b[flat(r['Block'])].add(r['District'])
BLOCK = {b: next(iter(d)) for b, d in _b.items() if len(d) == 1 and len(b) >= 5}; NAMES = sorted(set(FD) | set(ALSO), key=len, reverse=True)
def anywhere(r):   # 'DAUDNAGAR ,DISTT-AURANGABAD': the district is somewhere in the text, or a block that only one district has
    for t in (r['district'], r['centre'], r['city'], r['address']):
        ws = [flat(w) for w in re.split(r'[^A-Za-z]+', t)]; two = ws + [a + b for a, b in zip(ws, ws[1:])]
        for n in NAMES:
            if n in two: return FD.get(ALSO.get(n, n))
        for w in two:
            if w in BLOCK: return BLOCK[w]
    return None
off = collections.Counter(); allb = collections.Counter(); lost = collections.Counter()
for r in csv.DictReader(open(HERE + '/proof/ifsc-bihar.csv')):
    k = bank(r['bank'])
    if not k: continue
    allb[k] += 1; d = dname(r['district']) or dname(r['centre']) or dname(r['city']) or anywhere(r)
    if d: off[k, d] += 1
    else: lost[k] += 1; lost[r['district']] += 1
rep['official branches with no known district'] = sum(lost[k] for k, _ in B)
if '-v' in sys.argv: print([x for x in lost.most_common(70)], DN)
def far(a, b): return math.hypot((float(a['lat']) - float(b['lat'])) * 111000, (float(a['lon']) - float(b['lon'])) * 100200)
ours = collections.defaultdict(list)
for r in O:
    if r['kind'] == 'bank' and fine(r) and bank(r['name']): ours[bank(r['name']), district(r)].append(r)
before = collections.Counter(k for (k, _), v in ours.items() for _ in v)
for (k, d), L in ours.items():
    if not d or lost[k] > .05 * allb[k]: continue           # too many unread: this bank can't be judged fairly
    extra = len(L) - off[k, d] - (1 if lost[k] else 0)
    L.sort(key=lambda r: (r['trust'] != 'high', -int(r['listed']), -float(raw.get(r['id'], {}).get('conf') or 0)))
    while extra > 0:                                        # drop the one closest to a better one first
        i = min(range(1, len(L)), key=lambda i: (L[i]['trust'] == 'high', min(far(L[i], q) for q in L[:i])), default=0)
        if L[i]['trust'] == 'high': break
        r = L.pop(i); r['trust'] = 'low'; r['note'] = 'more branches than the official list has in this district'; extra -= 1
        if len(L) < 2: break
after = collections.Counter(bank(r['name']) for r in O if r['kind'] == 'bank' and fine(r))
rep['banks: official, before, after'] = {k: f'{allb[k]}, {before[k]}, {after[k]}' for k, _ in B}
# 2 post offices
G = {y for x in 'post office po s o b h so bo ho branch sub head'.split() for y in merge.words(x)}
key = lambda s: ''.join(w for w in merge.words(re.sub(r'\b[BSH]\.? ?O\b\.?', '', s)) if w not in G)
D = collections.defaultdict(set)
for r in csv.DictReader(open(sys.argv[1], encoding='utf8', errors='replace')):
    if r['statename'].strip().upper() == 'BIHAR': D[key(r['officename'])].add(r['pincode'])
names = list(D); PO = [r for r in O if r['kind'] == 'post office']
def listed(n, p):
    k = key(n); return len(k) >= 3 and any(q[:3] == p[:3] for x in ([k] if k in D else difflib.get_close_matches(k, names, 3, .85)) for q in D[x])
weak = [r for r in PO if not fine(r) and r['spot'] == 'ok']; ps = [pin(r) for r in weak]; sh = ps[:]; random.shuffle(sh)
up = [r for r, p in zip(weak, ps) if listed(r['name'], p)]
rep['post offices'] = {'ready before': sum(map(fine, PO)), 'weak, position ok': len(weak), 'raised': len(up), 'control: matches with a shuffled area': sum(listed(r['name'], p) for r, p in zip(weak, sh))}
for r in up: r['trust'] = 'good'; r['note'] = 'in India Post directory for this area'
# 3 types
FIX = [('government office', r'district administration|zila prashasan|collectorate|\b(sdo|bdo|dm) office'), ('clinic', r'\bivf\b|fertility|opticals?\b|optician|eye ?wear|lens ?kart'), ('coaching', r'\bacademy\b(?!.*(sport|cricket|dance|music|gun|martial))|\binstitute\b(?!.*medical)'), ('hospital', r'medical college')]
n = collections.Counter()
for r in O:
    if r['kind'] in ('business', 'shop', 'grocery', 'clothes and shoes', 'computer and online centre'):
        k = next((k for k, p in FIX if re.search(p, r['name'], re.I)), None)
        if k: n[f"{r['kind']} > {k}"] += 1; r['kind'] = k
    if r['kind'] == 'sight' and re.search(r'\b(colony|nagar|mohalla|tola)\s*$', r['name'], re.I): r['trust'] = 'low'; n['area shown as a sight'] += 1
rep['types changed'] = dict(n)
ready = [r for r in O if fine(r) and r['name']]; rep['ready'] = len(ready); rep['ready with phone'] = sum(r['phone'] == '1' for r in ready)
with gzip.open(HERE + '/bihar-final.csv.gz', 'wt', newline='') as f: w = csv.DictWriter(f, list(O[0])); w.writeheader(); w.writerows(O)
json.dump(rep, open(HERE + '/final-report.json', 'w'), indent=1); print(json.dumps(rep, indent=0))
if '-v' in sys.argv:
    random.seed(9); print([r['name'] + ' <' + r['kind'] for r in random.sample([r for r in O if r['kind'] in ('coaching', 'clinic', 'government office') and fine(r)], 25)])
    d = [r for r in O if r['note'].startswith(('more', 'no branch'))]; print(len(d), collections.Counter(r['note'] for r in d))
