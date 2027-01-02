"""Which single properties of a graph go with light builds, in each set of good graphs? Rank links."""
import pickle,sys,collections,numpy as np
from variants import *
def undirected(near): return {tuple(sorted(a[:2])) for a in near}
def feats(x):
    n=len(x['load']); near=x['near']; U=undirected(near); deg=np.zeros(n); brings=np.zeros(n); bringpull=np.zeros(n); out=np.zeros(n)
    for a,b in U: deg[a]+=1; deg[b]+=1
    for v,s,pull,k in near: brings[s]+=k; bringpull[s]+=k*pull; out[s]+=1
    w=base(x); lse=lambda w:np.log2(np.sum(2.**w)); W=[t for t in x['words']]; c=len(W[0])
    start=collections.Counter(W); rh=collections.Counter(min(w_[k:]+w_[:k] for k in range(c)) for w_ in W)
    both=sum(1 for v,s,p,k in near for v2,s2,p2,k2 in near if (v2,s2)==(s,v))/2
    return dict(size=n,links=len(U),loops=len(U)-n+1,arrows=len(near),back_and_forth=both,one_way=len(U)-both,lse=lse(w),top=max(x['load']),power=sum(x['power']),glue=sum(x['glue']),red=sum(x['red']),pist=sum(x['pist']),pistmax=max(x['pist']),extra=sum(x['extra']),strain=sum(x['torn']**2)/2,strainmax=max(x['torn']),pulls=sum(x['pulls']),twice=sum(x['twice']),only_pulled=sum(x['push']==0),only_pushed=sum(x['pulls']==0),three_one=sum((x['pulls']==1)),two_two=sum((x['push']>0)&(x['pulls']>1)),degmax=max(deg),deg3=sum(deg>=3),deg4=sum(deg>=4),leaves=sum(deg==1),idle=sum(brings==0),bringmax=max(brings),bring5=sum(brings>=6),starts=len(start),same=n-len(start),rhythms=len(rh),pullfrom=sum(x['frm']),lse_load=lse(x['load']),lse_glue=lse(x['glue']),lse_pist=lse(x['pist']),lse_bare=lse(x['load']-x['power']),sumload=sum(x['load']))
if __name__=='__main__':
    sets=['hunt','test1','rounds','like','drawn','backs','breedc','ab','ab2','3/10 n3.jso ','3/10 bred3d ','4/12 bred1 ','4/12 bred6 ','4/12 way43 ','4/12 leaf2 ','5/14 fam57 ']
    T={}
    for k in sets:
        F=[feats(x[0]) for x in D[k][1]]; T[k]={f:(0 if len({q[f] for q in F})<2 else float(np.corrcoef(rank([q[f] for q in F]),Y[k])[0,1])) for f in F[0]}
    print(' '*15,' '.join(k.strip()[-7:].rjust(7) for k in sets))
    for f in T['hunt']: print(f.ljust(15),' '.join(f'{T[k][f]:+7.2f}' for k in sets))
