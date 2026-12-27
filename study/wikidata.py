import urllib.request, urllib.parse, csv, io, gzip
Q = '''PREFIX wdt: <http://www.wikidata.org/prop/direct/> PREFIX wd: <http://www.wikidata.org/entity/> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?i ?c ?img ?en ?hi ?type WHERE { ?i wdt:P17 wd:Q668 . ?i wdt:P625 ?c . OPTIONAL { ?i wdt:P18 ?img } OPTIONAL { ?i rdfs:label ?en FILTER(LANG(?en)="en") } OPTIONAL { ?i rdfs:label ?hi FILTER(LANG(?hi)="hi") } OPTIONAL { ?i wdt:P31 ?type } }'''
for base in ('https://qlever.dev/api/wikidata', 'https://qlever.cs.uni-freiburg.de/api/wikidata', 'https://query.wikidata.org/sparql'):
    try:
        r = urllib.request.Request(base + '?' + urllib.parse.urlencode({'query': Q}), headers={'Accept': 'text/csv', 'User-Agent': 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)'})
        t = urllib.request.urlopen(r, timeout=300).read().decode(); break
    except Exception as e: print(base, e)
rows = list(csv.DictReader(io.StringIO(t))); items = {}
for x in rows: items.setdefault(x['i'], x)
print(base, 'items with a position in India', len(items), 'with a photo', sum(bool(x['img']) for x in items.values()))
gzip.open('out/wikidata.csv.gz', 'wt').write(t)
