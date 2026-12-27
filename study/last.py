import re,json
src=open('/tmp/keep/study/match.py').read()
a=src.index("# --- Wikivoyage"); b=src.index("print('places',len(P)")
src=src[:a].replace("print('   '","(lambda *z:None)('   '")
exec(src)
import statistics,random
sp=lambda p:p[4]=='extra'
O=[p for p in P if p[4]=='osm']; print('OSM unique',len(O),'with hours',sum('opening_hours' in p[3] for p in O),'named',sum('name' in p[3] for p in O))
pic=lambda p: W.get(p[3].get('wikidata'),[0,0,''])[2]
print('photo today possible: wikipedia tag',sum(bool(p[3].get('wikipedia')) for p in O),'commons/image tag',sum(bool(p[3].get('wikimedia_commons') or p[3].get('image')) for p in O))
ni={i for _,i in new.values()}
for k in ('sights','worship','transit','parks','schools','hospital'):
    L=[i for i,p in enumerate(P) if p[5]==k and p[3].get('name')]; now=sum(bool(P[i][3].get('wikipedia') or P[i][3].get('wikimedia_commons') or P[i][3].get('image')) for i in L); t=sum(bool(pic(P[i])) or i in ni or bool(P[i][3].get('wikipedia') or P[i][3].get('wikimedia_commons') or P[i][3].get('image')) for i in L); print(k,len(L),'now at most',now,'with wikidata',t)
S=pickle.load(open('/tmp/keep/study/samp.pkl','rb')); J=open('/tmp/keep/study/judge.py').read(); J=J[J.index("T=json"):J.index("print({k:(ok")]
pairs=pickle.load(open('/tmp/keep/study/pairs.pkl','rb'))
exec(J.replace("if hit: ok[p[5]]+=1; ex.append((p[5],p[3]['name'],*hit))","if hit: ok[p[5]]+=1; ex.append(i)")) 
fresh=[i for i in ex if not(pic(P[i]) or i in ni or P[i][3].get('wikipedia') or P[i][3].get('wikimedia_commons') or P[i][3].get('image'))]
f=collections.Counter(P[i][5] for i in fresh); print('by name from located photos, not known otherwise',{k:(f[k],round(f[k]/n[k]*tot[k])) for k in n},round(sum(f[k]/n[k]*tot[k] for k in n)))
# hours: two sources about one place
def day(s):
    s=s.lower(); 
    if '24/7' in s or '00:00-24:00' in s: return (0,24)
    m=re.search(r'(\d{1,2}):(\d\d)\s*-\s*(\d{1,2}):(\d\d)',s); return m and (int(m[1])+int(m[2])/60,int(m[3])+int(m[4])/60 or 24)
got={i:x for i,x in got.items() if not(x.get('brand')=='ICICI Bank' and P[i][3].get('amenity')!='atm')}; print('CLEAN',len(got),collections.Counter(P[i][4] for i in got))
c=collections.Counter(); bad=[]
for i,x in got.items():
    h=P[i][3].get('opening_hours')
    if not h: continue
    A1,B1=day(h),day(x['opening_hours'])
    if not A1 or not B1: c['unclear']+=1; continue
    d=max(abs(A1[0]-B1[0]),abs(A1[1]-B1[1])); c['same' if d==0 else 'within 1 h' if d<=1 else 'more']+=1
    if d>1: bad.append((x.get('brand'),h,x['opening_hours'][:50]))
print('hours OSM against chain',dict(c)); print(bad[:14])
print('icici kinds',collections.Counter((P[i][3].get('amenity')) for i,x in got.items() if x.get('brand')=='ICICI Bank'))
R=json.load(open('/tmp/keep/study/sites/sites.json')); hh=collections.defaultdict(list)
for r in R:
    if r['kind']=='chain' and r.get('ex'): hh[r['n'],r['host']].append(r['ex'])
for k,l in sorted(hh.items(),reverse=True)[:22]: print(k,len(l),'different',len(set(l)),[re.findall(r'"opens":\s*"([^"]*)"(?:,\s*"closes":\s*"([^"]*))?',e)[:1] for e in l][:5])
pt=W; print('settlement-like wikidata items with photo',sum(bool(w[2]) and bool(w[5]&{'Q532','Q515','Q3957','Q56436498','Q1549591','Q486972'}) for w in W.values()))
