import urllib.request as _u; _o = _u.build_opener(); _o.addheaders = [('User-Agent', 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)')]; _u.install_opener(_o)
import gzip, re, urllib.request, json, collections
u = 'https://dumps.wikimedia.org/commonswiki/latest/commonswiki-latest-geo_tags.sql.gz'
urllib.request.urlretrieve(u, 'g.gz'); n = 0; o = gzip.open('out/commons.csv.gz', 'wt'); first = 1
for l in gzip.open('g.gz', 'rt', errors='replace'):
    if not l.startswith('('): continue
    r = re.match(r"\((\d+),(\d+),'([^']*)',(\d),([-\d.]+|NULL),([-\d.]+|NULL),", l)
    if first: first = 0; print(l[:200])
    if not r or r[3] != 'earth' or 'NULL' in (r[5], r[6]): continue
    la, lo = float(r[5]), float(r[6])
    if 6 < la < 37.6 and 68 < lo < 97.6: n += 1; print(r[2], r[4], la, lo, sep=',', file=o)
print('Commons files with a position in the box around India', n)
