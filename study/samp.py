import pickle,random,collections,json
random.seed(5); P=pickle.load(open('/tmp/keep/study/P.pkl','rb')); pairs=pickle.load(open('/tmp/keep/study/pairs.pkl','rb')); by=collections.defaultdict(list)
for i,l in pairs: by[P[i][5]].append((i,l))
S=[]
for k,l in by.items(): S+=random.sample(l,min(250,len(l)))
ids=sorted({x for _,l in S for _,x in l}); pickle.dump(S,open('/tmp/keep/study/samp.pkl','wb')); open('/tmp/dl/disha-live-data/study/photo-ids.txt','w').write('\n'.join(map(str,ids))); print(len(S),len(ids))
