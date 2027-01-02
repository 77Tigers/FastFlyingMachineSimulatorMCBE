"""Which patterns in a graph go together with a miss of the estimate? Per set of builds: built - expected (after the line that fits best), against the number of times that a pattern is there, as correlation; then all sets together."""
import sys,collections,numpy as np
import forms; V=forms.V
def pat(x):
    A=x['near']; n=len(x['load']); W=x['words']; c=len(W[0]); out={}; by=collections.defaultdict(dict); inn=collections.defaultdict(set); to=collections.defaultdict(set)
    for v,b,pull,k in A: by[v,b]['pull' if pull else 'push']=k; inn[v].add(b); to[b].add(v)
    near={i:inn[i]|to[i] for i in range(n)}
    one=[p for p,k in by.items() if len(k)==2]
    out['pushed and pulled by one']=len(one)
    out[' .. once each']=sum(by[p]=={'push':1,'pull':1} for p in one)
    out['two move each other']=sum((b,v) in by for v,b in by)/2
    out['each pushes the other']=sum('push' in by[p] and 'push' in by.get((p[1],p[0]),{}) for p in by)/2
    out['each pulls the other']=sum('pull' in by[p] and 'pull' in by.get((p[1],p[0]),{}) for p in by)/2
    out['triangles']=sum(1 for a in range(n) for b in near[a] if b>a for d in near[a]&near[b] if d>b)
    edges=sum(len(v) for v in near.values())/2; out['loops']=edges-n+1
    out['4 or more partners']=sum(len(v)>3 for v in near.values())
    out['no push']=int((x['push']==0).sum())
    out['leaves']=sum(not to[i] for i in range(n)); out['pushes of one move']=sum(k==1 and not p for _,_,p,k in A); out['double pulls']=sum(p and k>1 for _,_,p,k in A)
    out['moved by 3 or more']=sum(len(v)>2 for v in inn.values()); out['moves 3 or more']=sum(len(v)>2 for v in to.values())
    for name in ('far','power','red','hold','longer','apart','torn','pist'): out['= '+name]=float(x[name].sum())/n if name!='torn' else float((x[name]**2).sum())
    out['= rows']=float(x['row'].sum())/n; out['= size']=n; out['words']=len({min(w[i:]+w[:i] for i in range(c)) for w in W})/1.0; out['words that are not one run']=sum(min(w[i:]+w[:i] for i in range(c)).strip('0').count('00')>0 for w in W)
    return out
T=collections.defaultdict(list)
for k,(_,v) in V.D.items():
    e=np.array([np.log2(np.sum(2.0**V.base(x[0]))) for x in v]); y=np.array([x[1] for x in v]); s=np.polyfit(e,y,1) if np.polyfit(e,y,1)[0]>0 else (0,y.mean()); r=y-np.polyval(s,e); P=[pat(x[0]) for x in v]
    for name in P[0]:
        a=np.array([p[name] for p in P],float)
        if a.std()>1e-9: T[name].append((np.corrcoef(a,r)[0,1],len(v),V.kind(k)))
print('+: heavier than it says'); rows=[]
for name,v in T.items():
    z=sum(c*n for c,n,_ in v)/np.sqrt(sum(n for _,n,_ in v)); rows.append((z,name,' '.join(f"{q} {np.average([c for c,n,g in v if g==q],weights=[n for c,n,g in v if g==q]):+.2f}" for q in ('good','new','old','held') if any(g==q for *_,g in v)),f"{sum(c>0 for c,_,_ in v)} of {len(v)} sets up"))
for z,*r in sorted(rows): print(f'{z:+5.1f}',*r,sep=' | ')
