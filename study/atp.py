import urllib.request as _u; _o = _u.build_opener(); _o.addheaders = [('User-Agent', 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)')]; _u.install_opener(_o)
import json, urllib.request, zipfile, collections, gzip, re
h = json.load(urllib.request.urlopen('https://data.alltheplaces.xyz/runs/latest.json')); print(h)
urllib.request.urlretrieve(h['output_url'], 'atp.zip'); z = zipfile.ZipFile('atp.zip'); n = collections.Counter(); per = collections.defaultdict(collections.Counter)
o = gzip.open('out/atp.ndjson.gz', 'wt')
for f in z.namelist():
    if not f.endswith('json'): continue
    try: t = z.read(f).decode('utf-8', 'replace')
    except Exception as e: print(f, e); continue
    if '"IN"' not in t and '"addr:country": "India"' not in t: continue
    for l in t.split('\n'):
        l = l.strip().rstrip(',')
        if not l.startswith('{"type": "Feature"') and not l.startswith('{"type":"Feature"'): continue
        try: d = json.loads(l)
        except Exception: continue
        p = d['properties']; g = d.get('geometry')
        if p.get('addr:country') not in ('IN', 'India'): continue
        s = p.get('@spider', f); per[s]['n'] += 1; per[s]['hours'] += 'opening_hours' in p; per[s]['geo'] += bool(g); per[s]['image'] += 'image' in p; per[s]['phone'] += 'phone' in p
        o.write(json.dumps({k: p.get(k) for k in ('@spider', 'brand', 'name', 'branch', 'opening_hours', 'phone', 'website', 'image', 'addr:postcode', 'end_date') if p.get(k)} | {'c': g and g.get('coordinates')}, ensure_ascii=False) + '\n')
o.close(); t = sum((v for v in per.values()), collections.Counter()); print('total', dict(t), 'spiders', len(per))
for s, v in sorted(per.items(), key=lambda a: -a[1]['n']): print(s, dict(v))
