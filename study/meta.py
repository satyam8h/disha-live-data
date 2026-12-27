import csv, gzip, random, time, urllib.request, urllib.parse, collections, io
R = list(csv.DictReader(open('study/try.csv'))); C = collections.Counter(); big = {500: [], 960: []}; slow = {500: [], 960: []}
for r in R:
    for w in (500, 960):
        u = 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(r['file'].replace(' ', '_'), safe='') + f'?width={w}'; t = time.time()
        try:
            a = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'DishaMaps-check/1.0 (https://github.com/satyam8h/disha-maps)'}), timeout=60); b = a.read()
            C[w, a.status, a.headers.get('content-type')] += 1; big[w].append(len(b) // 1000); slow[w].append(round(time.time() - t, 2))
        except Exception as e: C[w, repr(e)[:60]] += 1; print(u, repr(e)[:80])
        time.sleep(.6)
print(C); [print(w, 'kB middle', sorted(big[w])[len(big[w]) // 2], 'most', max(big[w]), 'seconds middle', sorted(slow[w])[len(slow[w]) // 2], 'most', max(slow[w])) for w in big if big[w]]
