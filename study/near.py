import gzip,pickle,collections,math,glob,json
P=pickle.load(open('/tmp/keep/study/P.pkl','rb')); f=glob.glob('/tmp/keep/study3/**/commons.csv.gz',recursive=True)[0]
C=[]; O=collections.Counter()
import csv
for r in csv.reader(gzip.open(f,'rt')): C.append((int(r[0]),int(r[1]),float(r[2]),float(r[3])))
pages={c[0] for c in C}; print('rows',len(C),'photos',len(pages))
import re
g=collections.defaultdict(list)
for c in C: g[int(c[2]*100),int(c[3]*100)].append(c)
def near(la,lo,r):
    x,y=int(la*100),int(lo*100); k=1+int(r/1000)
    for a in range(x-k,x+k+1):
        for b in range(y-k,y+k+1):
            for c in g.get((a,b),()):
                d=math.hypot(la-c[2],(lo-c[3])*math.cos(math.radians(la)))*111195
                if d<=r: yield d,c
T=collections.Counter(); H=collections.Counter(); want=set(); pairs=[]
for i,p in enumerate(P):
    if p[4]!='osm' or p[5] not in('sights','worship','hospital','schools','parks','transit','offices','hotels','halls','shopping','post') or not p[3].get('name'): continue
    T[p[5]]+=1; l=sorted(near(p[1],p[2],200))[:15]
    if l: H[p[5]]+=1; want|={c[0] for _,c in l}; pairs.append((i,[(round(d),c[0]) for d,c in l]))
print('our named places with a located photo within 200 m',{k:(H[k],T[k],round(100*H[k]/T[k],1)) for k in T}); print('photos to name',len(want))
S=collections.defaultdict(lambda:[0,0,0]); B=[0,0]
for l in gzip.open('/tmp/keep/far/towns.tsv.gz','rt'):
    r=l.rstrip('\n').split('\t'); s=S[r[6]]; s[0]+=1; k=sum(1 for _ in near(float(r[3]),float(r[4]),1000)); s[1]+=k>0; s[2]+=k>=3
t=[sum(s[j] for s in S.values()) for j in range(3)]; print('towns, villages and hamlets',t,{k:(v[0],round(100*v[1]/v[0],1)) for k,v in sorted(S.items(),key=lambda a:-a[1][0])[:12]}, 'Bihar',S['Bihar'])
ids=sorted(want); print(len(ids)); open('/tmp/dl/disha-live-data/study/photo-ids.txt','w').write('\n'.join(map(str,ids))); pickle.dump(pairs,open('/tmp/keep/study/pairs.pkl','wb'))
