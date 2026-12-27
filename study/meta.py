"""The rules of the companies' sites: robots.txt and their terms of use. No branch data is read here."""
import json, re, urllib.request, urllib.robotparser, html
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, urljoin
UA = 'DishaMaps-study/1.0 (+https://github.com/satyam8h/disha-maps)'; S = json.load(open('study/hosts.json'))
def get(u, n=2500000):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept': 'text/html,*/*'}), timeout=30); return r.read(n).decode('utf-8', 'replace'), r.url
def text(t):
    t = re.sub(r'<(script|style|noscript).*?</\1>', ' ', t, flags=re.S | re.I); t = re.sub(r'<(p|br|li|div|h\d|/p|/li|/div)\b[^>]*>', '\n', t, flags=re.I)
    return re.sub(r'[ \t\xa0]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
def main(h):
    p = h.split('.'); k = 3 if len(p) > 2 and p[-2] in ('co', 'org', 'bank', 'net', 'ac') else 2; return '.'.join(p[-k:])
KEY = re.compile(r'scrap|crawl|robot|spider|automat|data.?min|harvest|extract|reproduc|copied|copying|re-?distribut|republish|written (permission|consent)|prior (permission|consent|written)|personal.{0,20}non.?commercial|non.?commercial|commercial (use|purpose)|database|open (data|licen)|creative commons|free of charge', re.I)
def look(s):
    h = s['host']; d = {**s, 'robots': '', 'terms': {}}; links = {}
    try: d['robots'] = get(f'https://{h}/robots.txt', 60000)[0][:3000]
    except Exception as e: d['robots'] = 'ERR ' + repr(e)[:60]
    rp = urllib.robotparser.RobotFileParser(); rp.parse(([] if d['robots'].startswith('ERR') or '<html' in d['robots'].lower() else d['robots'].split('\n'))); d['may'] = rp.can_fetch(UA, s['url']); d['delay'] = rp.crawl_delay(UA)
    for u in (s['url'], f'https://www.{main(h)}/', f'https://{main(h)}/'):
        try: t, f = get(u)
        except Exception as e: d.setdefault('miss', []).append(u + ' ' + repr(e)[:60]); continue
        d['si'] = d.get('si') or 'singleinterface' in t.lower()
        for a, w in re.findall(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', t, re.S | re.I):
            if re.search(r'terms|disclaimer|legal|t&c|tnc|conditions of use|copyright|website polic', a + ' ' + text(w)[:80], re.I) and not re.search(r'\.pdf|offer|loan|contest|return|refund|javascript', a, re.I): links[urljoin(f, html.unescape(a.strip()))] = 1
    for b in ('terms-and-conditions', 'terms-of-use', 'terms-conditions', 'disclaimer'):
        if len(links) < 2: links[f'https://www.{main(h)}/{b}'] = 0
    for u in list(links)[:6]:
        try: t, f = get(u)
        except Exception: continue
        x = text(t); L = [q.strip() for q in re.split(r'\n+|(?<=[.;])\s+', x) if KEY.search(q) and 25 < len(q.strip())]
        d['terms'][f] = {'len': len(x), 'said': [q[:420] for q in dict.fromkeys(L)][:14]}
    return d
with ThreadPoolExecutor(16) as ex: R = list(ex.map(look, S))
json.dump(R, open('out/rules.json', 'w'), ensure_ascii=False); print(len(R), sum(bool(r['terms']) for r in R), sum(any(t['said'] for t in r['terms'].values()) for r in R))
