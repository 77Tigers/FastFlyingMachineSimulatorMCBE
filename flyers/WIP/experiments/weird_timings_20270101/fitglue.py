import json,sys,numpy as np
pl={}
for f in ('grid','new','sweep2','third'):
    for l in open(f'out/{f}.jsonl'):
        r=json.loads(l)
        if r['pl'] and r['pl']<99: k=(r['word'],r['shift']); pl[k]=min(r['pl'],pl.get(k,99))
best={}; skip=0
for l in open('out/glue.jsonl'):
    r=json.loads(l)
    if not r['table']: skip+=1; continue
    n,g=min(((int(n),g) for n,g in r['table'].items()),key=lambda a:1.5*a[0]+a[1]); w=r['word']; canon=max(w[i:]+w[:i] for i in range(len(w))); p=pl[w,r['shift']]
    if canon not in best or p<best[canon][0]: best[canon]=(p,n,g,r['shift'])
W=sorted(best); Y=np.array([best[w][0] for w in W],float); X=np.array([(1,best[w][1],best[w][2]) for w in W],float); x=np.linalg.lstsq(X,Y,rcond=None)[0]
print(len(W),skip,x.round(2),'corr',np.corrcoef(X@x,Y)[0,1].round(3),'off',abs(X@x-Y).mean().round(2))
if len(sys.argv)>1:
    for w in sorted(W,key=lambda w:(w.count('1')/len(w),w)):
        if 10*w.count('1')/len(w)>=3: p,n,g,s=best[w]; print(f"{w.count('1')}/{len(w)}",w,'n',n,'glue',g,'PL',p,round(float(np.dot(x,(1,n,g))),1))
