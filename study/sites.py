"""Do places' own pages say their hours? Only looks at one page each, only where robots.txt lets us, and keeps yes or no."""
import json, re, urllib.request, urllib.robotparser, ssl, collections
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
UA = 'DishaMaps-study/1.0 (+https://github.com/satyam8h/disha-maps)'; S = json.load(open('study/sites.json')); robots = {}
def get(u, n=1500000):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'text/html'}), timeout=20); return r.read(n).decode('utf-8', 'replace'), r.url
def allowed(u):
    p = urlparse(u); k = p.scheme + '://' + p.netloc
    if k not in robots:
        r = urllib.robotparser.RobotFileParser()
        try: r.parse(get(k + '/robots.txt', 200000)[0].split('\n'))
        except Exception: r.parse([])
        robots[k] = r
    return robots[k].can_fetch(UA, u)
def look(s):
    kind, host, n, url, name, i = s; d = {'kind': kind, 'host': host, 'n': n, 'id': i, 'url': url}
    try:
        if not allowed(url): return {**d, 'r': 'robots'}
        t, final = get(url)
    except Exception as e: return {**d, 'r': 'error', 'e': type(e).__name__ + str(e)[:60]}
    d['r'] = 'ok'; d['moved'] = urlparse(final).netloc.lower().removeprefix('www.') != host
    ld = ' '.join(re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', t, re.S | re.I))
    d['ld_hours'] = bool(re.search(r'openingHours', ld)); d['hours_any'] = d['ld_hours'] or 'openingHours' in t
    txt = re.sub(r'<(script|style).*?</\1>|<[^>]+>', ' ', t, flags=re.S)
    d['text_hours'] = bool(re.search(r'\b\d{1,2}([:.]\d\d)?\s*[ap]\.?m\b[^<]{0,12}(-|–|to|till)\s*\d{1,2}([:.]\d\d)?\s*[ap]\.?m', txt, re.I))
    d['rating'] = 'aggregateRating' in ld; d['og'] = 'og:image' in t; m = re.search(r'"openingHours[^:]*":\s*(.{0,160})', ld, re.S); d['ex'] = m[1].replace('\n', ' ') if m else ''
    return d
with ThreadPoolExecutor(24) as ex: R = list(ex.map(look, S))
json.dump(R, open('out/sites.json', 'w'), ensure_ascii=False)
for k in ('chain', 'own'): print(k, collections.Counter(r['r'] for r in R if r['kind'] == k), {f: sum(bool(r.get(f)) for r in R if r['kind'] == k) for f in ('ld_hours', 'hours_any', 'text_hours', 'rating', 'og')})
