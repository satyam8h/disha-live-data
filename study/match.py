import gzip,json,glob,collections,csv,re,math,sys,io,pickle
sys.path.insert(0,'/tmp/dl/disha-live-data/states'); from fold import keys
def m(a,b,c,d): return math.hypot(a-c,(b-d)*math.cos(math.radians(a)))*111195
P=[]
for f in glob.glob('/tmp/dl/placesdata/v1/*/*.json'):
    if '/alerts/' in f: continue
    cat=f.split('/')[-2]
    for p in json.load(open(f)).get('p',[]): P.append((p[0],p[1],p[2],p[3],'osm',cat,0))
seen=set(); Q=[]
for p in P:
    if p[0] not in seen: seen.add(p[0]); Q.append(p)
P=Q
for f in glob.glob('/tmp/places/more/v2/all/*.gz'):
    for p in json.loads(gzip.open(f).read())['p']: P.append((p[0],p[1],p[2],p[3],'extra','',p[4]))
print('places',len(P),collections.Counter(p[4] for p in P))
pickle.dump(P,open('/tmp/keep/study/P.pkl','wb'))
G=collections.defaultdict(list)
for i,p in enumerate(P):
    if p[3].get('name'): G[int(p[1]*50),int(p[2]*50)].append(i)
def near(la,lo,r):
    x,y=int(la*50),int(lo*50); k=1+int(r/2000)
    for a in range(x-k,x+k+1):
        for b in range(y-k,y+k+1):
            for i in G.get((a,b),()):
                d=m(la,lo,P[i][1],P[i][2])
                if d<=r: yield d,i
# --- All the Places: hours
A=[json.loads(l) for l in gzip.open('/tmp/keep/study2/atp/atp.ndjson.gz','rt')]
digits=lambda s: re.sub(r'\D','',s or '')[-10:]
by=collections.defaultdict(list)
for i,p in enumerate(P):
    d=digits(p[3].get('phone') or p[3].get('contact:phone'))
    if len(d)==10: by[d].append(i)
web=collections.defaultdict(list); wk=lambda u: re.sub(r'^https?://(www\.)?|[/?#].{0,0}$','',(u or '').split('?')[0].lower()).rstrip('/')
for i,p in enumerate(P):
    if p[3].get('website'): web[wk(p[3]['website'])].append(i)
got={}; how=collections.Counter(); n=0; moved=0
for a in A:
    if not a.get('opening_hours') or a.get('end_date'): continue
    n+=1; c=a.get('c'); b=[k for k in keys(a.get('brand') or a.get('name') or '') if len(k)>1]
    fits=lambda i: b and all(any(x.startswith(k) for x in keys(P[i][3].get('name','')+' '+P[i][3].get('brand',''))) for k in b[:2])
    hit=None
    w=web.get(wk(a.get('website')),[])
    if a.get('website') and len(w)==1 and wk(a['website']).count('/'): hit,h=w[0],'same page'
    if hit is None:
        l=[i for i in by.get(digits(a.get('phone')),[]) if fits(i)]
        if len(l)==1: hit,h=l[0],'same phone'
    if hit is None and c and len(c)==2 and isinstance(c[0],(int,float)):
        l=sorted((d,i) for d,i in near(c[1],c[0],150) if fits(i))
        if l: hit,h=l[0][1],'same brand within 150 m'
    if hit is not None: how[h]+=1; got[hit]=a
print('ATP branches with hours',n,'matched',len(got),how)
print(' of them already with hours',sum('opening_hours' in P[i][3] for i in got),' by list',collections.Counter(P[i][4] for i in got),collections.Counter(a.get('brand') for a in got.values()).most_common(12))
# --- Wikidata photos
W={}
for r in csv.DictReader(io.TextIOWrapper(gzip.open('/tmp/keep/study/wikidata/wikidata.csv.gz'),encoding='utf-8')):
    q=r['i'].split('/')[-1]; g=re.search(r'\(([-\d.]+) ([-\d.]+)\)',r['c'])
    if q not in W and g: W[q]=[float(g[2]),float(g[1]),r['img'],r['en'],r['hi'],set()]
    if q in W: W[q][5].add(r['type'].split('/')[-1])
tag=[p for p in P if re.fullmatch(r'Q\d+',p[3].get('wikidata',''))]; inn=[p for p in tag if p[3]['wikidata'] in W]
print('OSM places with a wikidata tag',len(tag),'known in the India list',len(inn),'with photo',sum(bool(W[p[3]['wikidata']][2]) for p in inn),'by kind',collections.Counter(p[5] for p in inn if W[p[3]['wikidata']][2]).most_common(9))
print(' with photo but no wikipedia tag',sum(bool(W[p[3]['wikidata']][2]) and not p[3].get('wikipedia') for p in inn))
used={p[3]['wikidata'] for p in tag}; new={}
for q,w in W.items():
    if not w[2] or q in used: continue
    K=[set(keys(x)) for x in (w[3],w[4]) if x]
    best=None
    for d,i in near(w[0],w[1],700):
        have=set(keys(P[i][3]['name']))|set(keys(P[i][3].get('name:en','')))
        for k in K:
            k={x for x in k if len(x)>1}
            if len(k)>=2 and len(k&have)/len(k|have)>=.6 and (best is None or d<best[0]): best=(d,i)
    if best: new[q]=best
print('photos of items without a tag',sum(1 for q,w in W.items() if w[2] and q not in used),'matched to our places by name and nearness',len(new),collections.Counter(P[i][5] or 'extra' for _,i in new.values()).most_common(8))
import random; random.seed(3)
for q in random.sample(sorted(new),25): d,i=new[q]; print('   ',W[q][3],'|',P[i][3]['name'],'|',round(d),'m')
# --- Wikivoyage
V=json.load(open('/tmp/keep/study2/voyage/voyage.json')); cnt=collections.Counter(); ex=[]
for v in V:
    k={x for x in keys(re.sub(r"\[\[|\]\]|'''?",'',v['name'])) if len(x)>1}
    if not k: continue
    best=None
    for d,i in near(v['lat'],v['lon'],500):
        have=set(keys(P[i][3]['name']))|set(keys(P[i][3].get('name:en','')))
        s=len(k&have)/len(k|have)
        if s>=.6 and (best is None or d<best[0]): best=(d,i)
    if best:
        cnt['matched']+=1
        for f in ('hours','price','content','image'): cnt[f]+=bool(v[f]) and (f!='content' or len(v[f])>40)
        cnt['hours new']+=bool(v['hours']) and 'opening_hours' not in P[best[1]][3]
print('Wikivoyage',len(V),dict(cnt)); print([ (v['name'],v['hours'],v['content'][:120]) for v in V if v['page'] in('Patna','Bodh Gaya')][:6])
pickle.dump(W,open('/tmp/keep/study/W.pkl','wb'))
