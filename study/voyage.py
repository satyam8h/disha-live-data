import urllib.request as _u; _o = _u.build_opener(); _o.addheaders = [('User-Agent', 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)')]; _u.install_opener(_o)
import urllib.request, bz2, re, collections, json
urllib.request.urlretrieve('https://dumps.wikimedia.org/enwikivoyage/latest/enwikivoyage-latest-pages-articles.xml.bz2', 'v.bz2')
t = bz2.open('v.bz2', 'rt', encoding='utf-8').read(); print(len(t)); out = []
for page in t.split('<page>')[1:]:
    title = re.search('<title>(.*?)</title>', page)[1]
    if ':' in title: continue
    for m in re.finditer(r'\{\{\s*(see|do|eat|drink|sleep|buy|listing|go)\s*\|(.*?)\n?\}\}', page, re.S | re.I):
        d = {k.strip(): v.strip() for k, v in re.findall(r'(?:^|\|)\s*(\w+)\s*=([^|]*)', m[2])}
        try: la, lo = float(d.get('lat', '')), float(d.get('long', ''))
        except ValueError: continue
        if 6 < la < 37.6 and 68 < lo < 97.6: out.append({'page': title, 'kind': m[1].lower(), 'lat': la, 'lon': lo, **{k: d.get(k, '')[:600] for k in ('name', 'hours', 'price', 'content', 'image', 'wikidata', 'phone', 'lastedit')}})
json.dump(out, open('out/voyage.json', 'w'), ensure_ascii=False); c = collections.Counter()
for d in out:
    c['n'] += 1
    for k in ('hours', 'price', 'content', 'image', 'wikidata'): c[k] += bool(d[k])
print('listings with a position in the box around India', dict(c))
