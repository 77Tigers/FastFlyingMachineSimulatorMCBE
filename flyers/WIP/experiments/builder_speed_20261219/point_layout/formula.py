"""formula.py FILE.jsonl..: how well does the place of the pistons alone predict the weight of every segment, and the PL?
Lines {"name","steps","f"} with f = loads, glue, power and pistons (with the glue that they need) of one flyer.
Glue and power of a segment are fitted on all graphs but one and tested on that one. The pistons it carries are taken as known (from the graph)."""
import json,sys,collections
import numpy as np
rows=[json.loads(l) for f in sys.argv[1:] for l in open(f)]

def mst(p):
    """Length of the shortest tree between the points, no extra points."""
    if len(p)<2: return 0
    d=np.abs(p[:,None]-p[None]).sum(2); best=d[0].copy(); todo=np.ones(len(p),bool); todo[0]=False; total=0
    while todo.any():
        i=np.where(todo,best,1e9).argmin(); total+=best[i]; todo[i]=False; best=np.minimum(best,d[i])
    return total

def guess(f,own):
    """Which segment powers each piston, if only the places of the pistons are known: the one that gets least heavy by it. Two pistons next to each other share."""
    n=len(f['loads']); low=[np.array(sorted(o),float).min(0) if o else None for o in own]; high=[np.array(sorted(o),float).max(0) if o else None for o in own]
    ride=np.array(f['loads'])-np.array(f['glue'])-np.array(f['power']); size=lambda s,a,b:ride[s]+1.4*(b-a).sum()
    there=[]; extra=np.zeros(n); lend=[set() for _ in own]
    for p in sorted(f['pistons'],key=lambda p:len(p['feeds'])):
        y,z,x=p['at']; best=None
        for s,dx in p['feeds']:
            if low[s] is None: continue
            q=np.array([y,z,x+dx],float)
            if any(t[0]==s and t[2]<2 and np.abs(t[1]-q).sum()<=2 for t in there): best=(-1,s,q,[t for t in there if t[0]==s and t[2]<2 and np.abs(t[1]-q).sum()<=2][0]); break
            a,b=np.minimum(low[s],q),np.maximum(high[s],q)
            cost=1.6**(size(s,a,b)+extra[s]+1)-1.6**(size(s,low[s],high[s])+extra[s])
            if best is None or cost<best[0]: best=(cost,s,q,None)
        if best is None: continue
        _,s,q,t=best
        if t: t[2]+=1; continue
        there.append([s,q,1]); extra[s]+=1; lend[s].add(tuple(q)); low[s]=np.minimum(low[s],q); high[s]=np.maximum(high[s],q)
    return lend

def features(f):
    P=f['pistons']; at=np.array([p['at'] for p in P],float); out=[]
    lent=guess(f,[{(p['at'][0],p['at'][1],n[3]) for p in P for n in p['needs'] if n[0]==s} for s in range(len(f['loads']))])
    for s in range(len(f['loads'])):
        own={(p['at'][0],p['at'][1],n[3]) for p in P for n in p['needs'] if n[0]==s}; lend={tuple(p['power'][1:]) for p in P if p['power'][0]==s}
        if not own: out.append(None); continue
        full=np.array(sorted(own|lend),float); pts=np.array(sorted(own),float); glue=np.array(sorted({tuple(n[1:]) for p in P for n in p['needs'] if n[0]==s}|lend),float)
        maybe=np.array(sorted(own|lent[s]),float)
        low,high=pts.min(0),pts.max(0); size=high-low
        mine=np.array([any(n[0]==s for n in p['needs']) for p in P])
        inside=((at>=low-1)&(at<=high+1)).all(1)&~mine
        pushes=sum(p['v']==s and not p['pull'] for p in P); pulls=sum(p['v']==s and p['pull'] for p in P); held=sum(p['v']!=s for p,m in zip(P,mine) if m)
        out.append(dict(one=1,boxg=np.ptp(maybe,0).sum(),treeg=mst(maybe),lendg=len(lent[s]),treep=mst(full),boxp=np.ptp(full,0).sum(),lend=len(lend),exact=mst(glue),box=size.sum(),flat=size[0]+size[1],along=size[2],points=len(pts),tree=mst(pts),crowd=inside.sum(),near=inside.sum()/(1+size.sum()),pushes=pushes,pulls=pulls,held=held,boxn=size.sum()*max(len(pts)-3,0)**.5))
    return out

best=collections.defaultdict(lambda:99)
for r in rows: best[r['name']]=min(best[r['name']],max(r['f']['loads']))
data=[]
for r in rows:
    if max(r['f']['loads'])>1.5*best[r['name']]+2: continue # fallen apart
    f=r['f']; x=features(f)
    if None in x: continue
    data.append((r['name'],r['steps'],x,np.array(f['glue'])+np.array(f['power']),np.array(f['loads'])-np.array(f['glue'])-np.array(f['power']),np.array(f['loads'])))
names=sorted({d[0] for d in data}); print(len(data),'flyers',len(names),'graphs')
def rank(a): return np.argsort(np.argsort(a,kind='stable'),kind='stable')
def corr(a,b):
    ra,rb=[np.array([(v<w).sum()+(v==w).sum()/2 for w in q]) for q in(a,b) for v in [np.array(q)]]
    return np.corrcoef(ra,rb)[0,1] if ra.std()>0 and rb.std()>0 else np.nan
soft=lambda l:np.log((1.6**np.array(l,float)).sum())/np.log(1.6)
def test(keys,heavy=True):
    err,pl,light=[],[],[]
    by=collections.defaultdict(lambda:([],[]))
    for out in names:
        X,Y,W=[],[],[]
        for n,st,x,y,ride,load in data:
            if n==out: continue
            top=load.max()
            for i in range(len(y)): X.append([x[i][k] for k in keys]);Y.append(y[i]);W.append(1.3**(load[i]-top) if heavy else 1)
        w=np.sqrt(np.array(W)); c=np.linalg.lstsq(np.array(X,float)*w[:,None],np.array(Y)*w,rcond=None)[0]
        for n,st,x,y,ride,load in data:
            if n!=out: continue
            g=np.array([[a[k] for k in keys] for a in x],float)@c
            light.append(max(load)<=best[n]+1); err+=list(g-y); pl.append(max(g+ride)-max(load)); by[n,st][0].append(soft(g+ride)); by[n,st][1].append(soft(load))
    r={k:corr(*v) for k,v in by.items() if len(v[0])>=8}
    r=collections.defaultdict(list,{st:[v for (n,s),v in r.items() if s==st and not np.isnan(v)] for st in {k[1] for k in r}})
    whole=collections.defaultdict(lambda:([],[]))
    for (n,st),v in by.items(): whole[n][0].extend(v[0]); whole[n][1].extend(v[1])
    r['all']=[corr(*v) for v in whole.values()]
    e,p,light=np.array(err),np.array(pl),np.array(light)
    print(f"{'+'.join(keys):44} segment error {np.sqrt((e**2).mean()):.2f}  PL: off by {p.mean():+.2f}, spread {p.std():.2f}, within 2: {100*(abs(p)<=2).mean():.0f}% (of the lightest {100*(abs(p[light])<=2).mean():.0f}%, {p[light].mean():+.2f} {p[light].std():.2f})  ranking "+' '.join(f'{s}:{np.nanmean(v):.2f}' for s,v in r.items()),'weights',np.round(c,2))
for keys in (['one'],['one','box'],['one','boxp','lend'],['one','boxg','lendg'],['one','treeg','boxg','lendg'],['one','treeg','boxg','lendg','points','pushes','pulls','held'],['one','exact']): test(keys)
