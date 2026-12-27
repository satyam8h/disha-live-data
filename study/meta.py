import json, urllib.request, urllib.parse, time, re, html, random, os
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)'}
F = json.load(open('study/files.json')); out = {}; bad = 0
clean = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()
for k in range(0, len(F), 50):
    q = {'action': 'query', 'format': 'json', 'formatversion': 2, 'titles': '|'.join('File:' + f for f in F[k:k + 50]), 'prop': 'imageinfo', 'iiprop': 'size|mime|extmetadata|url', 'iiurlwidth': 250, 'iiextmetadatafilter': 'Artist|LicenseShortName|Restrictions|Credit|Attribution', 'maxlag': 5}
    for t in range(5):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php', data=urllib.parse.urlencode(q).encode(), headers=UA), timeout=90).read())
            if 'error' in d: raise RuntimeError(d['error'].get('code'))
            back = {n['to']: n['from'] for n in d['query'].get('normalized', [])}
            for p in d['query']['pages']:
                i = (p.get('imageinfo') or [None])[0]
                if not i: continue
                m = {a: clean(b.get('value')) for a, b in i.get('extmetadata', {}).items()}
                out[back.get(p['title'], p['title'])[5:]] = [i['width'], i['height'], i['mime'], m.get('Artist', ''), m.get('LicenseShortName', ''), m.get('Restrictions', ''), i.get('thumburl', ''), m.get('Attribution', '')]
            break
        except Exception as e: bad += 1; print(k, repr(e)[:100]); time.sleep(10 * (t + 1))
    time.sleep(.5)
json.dump(out, open('out/meta.json', 'w'), ensure_ascii=False); print('files', len(F), 'known', len(out), 'troubles', bad)
S = json.load(open('study/look.json')); os.makedirs('out/t', exist_ok=True)
for n, f in enumerate(S):
    u = out.get(f, [''] * 7)[6]
    if not u: continue
    try: open(f'out/t/{n}.jpg', 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())
    except Exception as e: print(f, repr(e)[:80])
    time.sleep(.3)
