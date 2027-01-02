"""Which glue of the estimate is there in real flyers? Built glue per segment as a sum of the reasons that the estimate has for it: glue.py DEBUG_EXE   (after totals.py)"""
import sys,os,pickle,collections,numpy as np
sys.path.append('../../../../tools'); import graphs
exe=os.path.abspath(sys.argv[1]); R=[x for x in pickle.load(open('out/totals.pkl','rb')) if x['built'].max()<1000]; X,Y,W,F=[],[],[],[]
for k,x in enumerate(R):
    s=graphs.estimate(exe,x['graph']); push=collections.Counter(); pull=collections.Counter()
    for (v,kind,b),c in x['graph'][1].items(): (push if kind=='push' else pull)[v]+=c
    for i,p in enumerate(s['parts']): X.append([*p['dbg'],p['power'],p['redstone'],1]); Y.append([x['built'][i][0],x['built'][i][1]]); F.append(k); W.append((push[i],pull[i]))
X,Y,F=np.array(X),np.array(Y,float),np.array(F); names=['row (pushes, pulls)','held beside it','longer','pull apart from push','way to far power','power for others','own power','always']
print(len(R),'flyers',len(X),'segments'); print('said per segment',dict(zip(names,X.mean(0).round(2))),'built glue',Y[:,0].mean().round(2),'power',Y[:,1].mean().round(2))
for t,y in (('glue',Y[:,0]),('power',Y[:,1])):
    c=np.linalg.lstsq(X,y,rcond=None)[0]; print('a block that the estimate has is so many in the flyer,',t,{n:round(float(v),2) for n,v in zip(names,c)},'spread left',round(float(np.std(y-X@c)),2),'before',round(float(np.std(y)),2))
D=collections.defaultdict(list)
for w,x,y in zip(W,X,Y): D[w].append([*x[:7],*y])
print('pushes+pulls: count | row held longer apart far | = said, built | power said, built')
for w,v in sorted(D.items()):
    if len(v)>25: m=np.mean(v,0); print(f'{w[0]}+{w[1]} {len(v):5} |',' '.join(f'{a:4.1f}' for a in m[:5]),f'| {m[:5].sum():5.1f} {m[7]:5.1f} | {m[5]+m[6]:.1f} {m[8]:.1f}')
