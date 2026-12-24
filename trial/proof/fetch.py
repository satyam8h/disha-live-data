"""Outside proof for the Bihar trial: the public bank branch list, and one visit to 600 places' own websites."""
import concurrent.futures as F, csv, io, json, re, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser, duckdb
UA = 'DishaPlaceCheck/1.0 (+https://github.com/satyam8h/disha-live-data; one visit per place)'
def get(u, t=20, most=600000):
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'text/html,*/*'}), timeout=t) as r: return r.read(most)
try:
    v = json.loads(get('https://api.github.com/repos/razorpay/ifsc/releases/latest'))
    u = next(a['browser_download_url'] for a in v['assets'] if a['name'] == 'IFSC.csv'); print(v['tag_name'], u)
    rows = [r for r in csv.DictReader(io.StringIO(get(u, 120, 10**9).decode('utf8'))) if 'BIHAR' in r['STATE'].upper()]
    with open('trial/proof/ifsc-bihar.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['bank', 'ifsc', 'branch', 'centre', 'district', 'city', 'address'])
        for r in rows: w.writerow([r['BANK'], r['IFSC'], r['BRANCH'], r['CENTRE'], r['DISTRICT'], r['CITY'], r['ADDRESS']])
    print('branches', len(rows))
except Exception as e: print('bank list failed', repr(e))
ids = open('trial/proof/web-ids.txt').read().split()
db = duckdb.connect(); db.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'; CREATE TABLE ids(id VARCHAR)"); db.executemany('INSERT INTO ids VALUES (?)', [[i] for i in ids])
P = db.execute("""SELECT p.id, p.names.primary, p.websites, p.phones, p.addresses[1].locality FROM read_parquet('s3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*', hive_partitioning=1) p
  JOIN ids USING (id) WHERE p.bbox.xmin BETWEEN 83.2 AND 88.4 AND p.bbox.ymin BETWEEN 24.2 AND 27.6""").fetchall()
print('places', len(P))
SHARED = re.compile(r'facebook|fb\.com|instagram|youtu|twitter|(^|\.)x\.com|linkedin|whatsapp|wa\.me|google|goo\.gl|g\.page|justdial|indiamart|sulekha|linktr|bit\.ly|t\.me|zomato|swiggy|practo|mappls', re.I)
plain = lambda s: re.sub(r'[^\w]+', ' ', unicodedata.normalize('NFKC', s or '').lower())
host = lambda u: urllib.parse.urlsplit(u if '//' in u else 'http://' + u).netloc.lower()
def visit(p):
    i, name, sites, phones, town = p
    u = next((s for s in sites or [] if not SHARED.search(host(s))), None)
    if not u: return [i, 'shared page', '', '', '', '']
    if '//' not in u: u = 'http://' + u
    h = host(u)
    try:
        rp = urllib.robotparser.RobotFileParser()
        try: rp.parse(get(f'{urllib.parse.urlsplit(u).scheme}://{h}/robots.txt', 10).decode('utf8', 'ignore').splitlines())
        except Exception: rp.allow_all = True
        if not rp.can_fetch(UA, u): return [i, 'asked not to visit', h, '', '', '']
        t = get(u).decode('utf8', 'ignore'); text = plain(re.sub(r'<(script|style)[\s\S]*?</\1>|<[^>]+>', ' ', t)); digits = re.sub(r'\D', '', t)
        ws = [x for x in plain(name).split() if len(x) >= 4]
        return [i, 'opened', h, round(sum(x in text for x in ws) / len(ws), 2) if ws else '', int(any(len(q) >= 10 and q[-10:] in digits for q in (re.sub(r'\D', '', q) for q in phones or []))), int(bool(town) and plain(town).strip() in text)]
    except urllib.error.HTTPError as e: return [i, f'http {e.code}', h, '', '', '']
    except Exception as e: return [i, 'failed ' + type(getattr(e, 'reason', e)).__name__, h, '', '', '']
with F.ThreadPoolExecutor(16) as ex: R = list(ex.map(visit, P))
with open('trial/proof/sites.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'result', 'site', 'name', 'phone', 'town']); w.writerows(R)
