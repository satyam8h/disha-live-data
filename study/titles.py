import json, urllib.request, urllib.parse, time
ids = open('study/photo-ids.txt').read().split(); out = {}; bad = 0
for k in range(0, len(ids), 50):
    q = {'action': 'query', 'format': 'json', 'pageids': '|'.join(ids[k:k + 50]), 'prop': 'categories', 'clshow': '!hidden', 'cllimit': 'max', 'maxlag': 5}
    for t in range(5):
        try:
            r = urllib.request.Request('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(q), headers={'User-Agent': 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)'})
            d = json.loads(urllib.request.urlopen(r, timeout=60).read())
            if 'error' in d: raise RuntimeError(d['error'].get('code'))
            for i, p in d['query']['pages'].items(): e = out.setdefault(i, [p.get('title', ''), []]); e[1] += [c['title'][9:] for c in p.get('categories', [])]
            if 'continue' in d: q.update(d['continue']); continue
            break
        except Exception as e: bad += 1; print(k, repr(e)[:120]); time.sleep(10 * (t + 1))
    time.sleep(.4)
json.dump(out, open('out/titles.json', 'w'), ensure_ascii=False); print('titles', len(out), 'of', len(ids), 'troubles', bad)
