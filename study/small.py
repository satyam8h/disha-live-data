import urllib.request, json
def get(u, data=None):
    try:
        r = urllib.request.Request(u, data=data, headers={'User-Agent': 'DishaMaps-study/1.0 (https://github.com/satyam8h/disha-maps)', 'Accept': 'application/json'}); b = urllib.request.urlopen(r, timeout=120).read(); return json.loads(b)
    except Exception as e: return repr(e)[:200]
m = get('https://api.mangrove.reviews/geo?xmin=68&ymin=6&xmax=97.6&ymax=37.6'); print('mangrove geo', str(m)[:300])
m = get('https://api.mangrove.reviews/reviews?limit=100000&maresi_subjects=false'); L = m.get('reviews', []) if isinstance(m, dict) else []; print('mangrove all', len(L), str(m)[:200])
import re
ind = [x for x in L if (g := re.match(r'geo:([-\d.]+),([-\d.]+)', x['payload'].get('sub', ''))) and 6 < float(g[1]) < 37.6 and 68 < float(g[2]) < 97.6]
print('mangrove in the box around India', len(ind), [x['payload'].get('sub', '')[:90] for x in ind[:20]])
cities = {'Delhi': (77.21, 28.63), 'Mumbai': (72.83, 18.93), 'Bengaluru': (77.59, 12.97), 'Patna': (85.14, 25.61), 'Kochi': (76.27, 9.97), 'Jaipur': (75.82, 26.92), 'Hyderabad': (78.47, 17.38), 'Kolkata': (88.35, 22.57), 'Chennai': (80.27, 13.08), 'Muzaffarpur': (85.39, 26.12)}
for c, (x, y) in cities.items():
    d = .05; p = get(f'https://api.panoramax.xyz/api/search?bbox={x-d},{y-d},{x+d},{y+d}&limit=1000'); print('panoramax', c, len(p['features']) if isinstance(p, dict) and 'features' in p else p)
    k = get(f'https://api.openstreetcam.org/2.0/photo/?lat={y}&lng={x}&radius=2000&itemsPerPage=50'); print('kartaview', c, str(k.get('status') if isinstance(k, dict) else k)[:150], k.get('result', {}).get('totalFilteredItems') if isinstance(k, dict) and isinstance(k.get('result'), dict) else '')
