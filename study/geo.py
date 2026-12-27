import urllib.request as _u; _o = _u.build_opener(); _o.addheaders = [('User-Agent', 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)')]; _u.install_opener(_o)
import gzip, re, urllib.request, json, collections
u = 'https://dumps.wikimedia.org/commonswiki/latest/commonswiki-latest-geo_tags.sql.gz'
urllib.request.urlretrieve(u, 'g.gz'); n = 0; o = gzip.open('out/commons.csv.gz', 'wt'); first = 1
for l in gzip.open('g.gz', 'rt', errors='replace'):
    if not l.startswith('INSERT'): 
        if first and ('`gt_' in l): print(l.strip())
        continue
    for r in re.findall(r"\((\d+),(\d+),'([^']*)',(\d),([-\d.]+|NULL),([-\d.]+|NULL),", l):
        try: la, lo = float(r[4]), float(r[5])
        except ValueError: continue
        if r[2] == 'earth' and 6 < la < 37.6 and 68 < lo < 97.6: n += 1; print(r[1], r[3], la, lo, sep=',', file=o)
    if first < 3: first += 1; print(l[:400])
print('Commons files with a position in the box around India', n)
