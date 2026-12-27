import pickle,json,collections,glob,sys,re,random
sys.path.insert(0,'/tmp/dl/disha-live-data/states'); from fold import keys
P=pickle.load(open('/tmp/keep/study/P.pkl','rb')); S=pickle.load(open('/tmp/keep/study/samp.pkl','rb')); pairs=pickle.load(open('/tmp/keep/study/pairs.pkl','rb'))
T=json.load(open(glob.glob('/tmp/keep/study4/**/titles.json',recursive=True)[0])); tot=collections.Counter(P[i][5] for i,_ in pairs)
GEN=set(k for w in 'temple mandir masjid mosque church hotel school college hospital park station road india the of and shri sri new government public garden museum fort railway metro bus stop post office market mall gurudwara kovil koil lake hall centre center dr st saint high primary higher secondary medical institute university library ground stadium house bank'.split() for k in keys(w))
n=collections.Counter(); ok=collections.Counter(); ex=[]
for i,l in S:
    p=P[i]; n[p[5]]+=1
    N=[set(keys(x)) for x in (p[3].get('name',''),p[3].get('name:en','')) if x]
    hit=None
    for d,x in l:
        t=T.get(str(x))
        if not t: continue
        for s in [re.sub(r'^File:|\.\w+$','',t[0]),*t[1]]:
            h=set(keys(re.sub(r'\d+',' ',s)))
            for k in N:
                own={w for w in k-GEN if len(w)>2}
                if own and own<=h and (len(own)>=2 or len(k)>=2 and k<=h): hit=(d,t[0],s); break
            if hit: break
        if hit: break
    if hit: ok[p[5]]+=1; ex.append((p[5],p[3]['name'],*hit))
print({k:(ok[k],n[k],tot[k],'about',round(ok[k]/n[k]*tot[k])) for k in n}); print('all',round(sum(ok[k]/n[k]*tot[k] for k in n)))
random.seed(8)
for e in random.sample(ex,min(40,len(ex))): print(' |'.join(str(x)[:75] for x in e))
