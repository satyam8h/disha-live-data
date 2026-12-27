"""The Ministry of Rural Development's list of habitations (github.com/datameet/pmgsy-geosadak, data/Habitation; block names from github.com/pratapvardhan/rural-facilities-pmgsy) as one table. Made once.
habitations.py <hab folder> <rural-facilities-pmgsy folder> <out.tsv.gz>: name, block, lat, lon, people"""
import collections, csv, glob, gzip, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dbf import dbf, points
names = collections.defaultdict(collections.Counter); at = {}
for f in glob.glob(sys.argv[1] + '/*/*.dbf'):
    for r in dbf(f):
        if r: at[r['HAB_ID']] = r['BLOCK_ID']
for f in glob.glob(sys.argv[2] + '/*.csv'):   # only the rural facilities say what a block is called
    for r in csv.DictReader(open(f, encoding='utf-8', errors='replace')):
        if r['Habitation ID'] in at: names[at[r['Habitation ID']]][r['Block'].strip()] += 1
block = {k: v.most_common(1)[0][0] for k, v in names.items()}
print('blocks', len(set(at.values())), 'with a name', len(block)); c = collections.Counter()
def nice(s):
    s = re.sub(r'\s+', ' ', s).strip(' .,-/'); return s.title().replace("'S", "'s") if s.isupper() or s.islower() else s
out = []
for d in sorted(glob.glob(sys.argv[1] + '/*')):
    for r, p in zip(dbf(glob.glob(d + '/*.dbf')[0]), points(glob.glob(d + '/*.shp')[0])):
        if not r: c['deleted'] += 1; continue
        n = nice(re.sub(r'\([^)]*\)?|\bUPS\b', ' ', r['HAB_NAME'])); b = nice(block.get(r['BLOCK_ID'], ''))
        if not p or not (6 < p[1] < 37.6 and 68 < p[0] < 97.6): c['no spot'] += 1; continue
        if len(re.sub(r'[^A-Za-z]', '', n)) < 3: c['no name'] += 1; continue
        if not b: c['no block'] += 1
        out.append((n, b, round(p[1], 4), round(p[0], 4), r['TOT_POPULA'] if r['TOT_POPULA'].isdigit() else ''))
with gzip.open(sys.argv[3], 'wt') as o:
    for r in sorted(set(out), key=lambda r: (r[1], r[0], r[2])): print(*r, sep='\t', file=o)
print(len(out), len(set(out)), c)
