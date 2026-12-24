import csv,gzip,json,random,collections,statistics,math,re
random.seed(24)
D='/tmp/dl/disha-live-data/trial/'
O=[r for r in csv.DictReader(gzip.open(D+'bihar.csv.gz','rt'))]
for r in O: r['lat']=float(r['lat']);r['lon']=float(r['lon'])
raw=list(csv.DictReader(gzip.open(D+'overture.csv.gz','rt')))
T=collections.defaultdict(list)
for r in raw:
    t=re.sub(r'\s*(Sub-District|\(.*\))$','',r['town'].strip()).title()
    if re.fullmatch(r"[A-Za-z .'-]{3,30}",t): T[t].append((float(r['lat']),float(r['lon'])))
skip={'Bihar','India','Patna District','East Champaran','West Champaran','Saran','Rohtas','Bhojpur','Nalanda','Vaishali'}
A={t:(statistics.median(a for a,_ in v),statistics.median(b for _,b in v),4) for t,v in T.items() if len(v)>=25 and t not in skip}
for w,k in {'Kankarbagh':'kankarbagh','Boring Road':'boring road','Rajendra Nagar':'rajendra nagar','Bailey Road':'bailey road','Ashok Rajpath':'ashok rajpath','Digha':'digha','Anisabad':'anisabad','Saguna More':'saguna','Phulwari Sharif':'phulwari','Patna City (old city)':'patna city','Khagaul':'khagaul','Patliputra Colony':'patliputra colony'}.items():
    v=[(float(r['lat']),float(r['lon'])) for r in raw if k in r['name'].lower() and 85<float(r['lon'])<85.29 and 25.5<float(r['lat'])<25.68]
    if len(v)>=8: A['Patna: '+w]=(statistics.median(a for a,_ in v),statistics.median(b for _,b in v),1.3)
    print(w,len(v),A.get('Patna: '+w))
G=collections.defaultdict(list)
for i,r in enumerate(O):
    if r['name'] and r['sources']!='osm' and r['spot']=='ok' and r['kind']!='airport': G[int(r['lat']/.05),int(r['lon']/.05)].append(r)
out=[];key={}
for n,(la,lo,rad) in sorted(A.items()):
    for R in (rad,rad*2):
        c=[r for y in range(-3,4) for x in range(-3,4) for r in G.get((int(la/.05)+y,int(lo/.05)+x),()) if math.hypot((r['lat']-la)*111,(r['lon']-lo)*100)<=R]
        g={'low':[],'ov':[],'more':[]}
        for r in c: g['low' if r['trust']=='low' else 'ov' if r['sources']=='overture' else 'more'].append(r)
        if len(g['ov'])>=28: break
    pick=[]
    for k,m in (('low',12),('more',10),('ov',28)):
        random.shuffle(g[k]); pick+=g[k][:m]
    if len(pick)<25: continue
    random.shuffle(pick)
    out.append({'n':n,'p':[[r['name'][:90],r['kind'],round(r['lat'],5),round(r['lon'],5)] for r in pick]})
    key[n]=[[r['id'],r['trust'],r['sources']] for r in pick]
print(len(out),sum(len(a['p']) for a in out)); 
open('areas.json','w').write('[\n'+',\n'.join(json.dumps(a,ensure_ascii=False,separators=(',',':')) for a in out)+'\n]')
json.dump(key,open(D+'check-key.json','w'),ensure_ascii=False)
for a in out:
    if a['n'] in('Sonepur','Sakra'): print(a['n'],[p[:2] for p in a['p'][:14]])
