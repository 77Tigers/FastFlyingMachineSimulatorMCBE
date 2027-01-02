"""Does mend.py find the pair of the PL10 flyer again when its segments are free? The old layout has a pair of twins; here without any symmetry."""
import json, random, argparse, sys, mend; from mend import E
d=json.load(open('out/p10.json')); w=dict(c=8,slime=d['slime'],segments=d['segments']); cells=[tuple(x) for x in {tuple(x) for x in map(tuple,d['cells'])}]
def go(free, pl, must='must', seconds=60, cells=cells):
    now=dict(w,cells=cells); W=E.World(now); near={s:{t for t in range(3) if t!=s} for s in range(3)}; now.update(E.any_graph(W,free,near,free,0)); turns=[E.Turn(W.segments,[0,1,2],(1,0,0,1),0,0,0)]
    pistons=[]
    for q,at in d['pistons']:
        if len(q['roles'])==2: q=dict(q,roles=[dict(q['roles'][0],leaves=[0 if tuple(at[:2])==LANE0 else 1]),q['roles'][1]])
        pistons.append((q,tuple(at)))
    a=argparse.Namespace(near=2,shift=99,pl=pl,time=seconds,jobs=6,slick=False,relays=False,quiet=False,no_hint=True,set='',verbose=False,hard=False,fewest=False,pin=None,off=(),lazy=True,pairs=must)
    f,t,l=E.solve(a,random.Random(0),now,W,turns,[0,1,2],{s:turns[0] for s in range(3)},dict(cells=cells,pistons=pistons),free); return f,t,l
LANE0=(0,1)
for q,at in d['pistons']:
    if len(q['roles'])==2: print(at,q['roles'][0].get('leaves'),q['roles'][1]['carry'])
for free in ([2],[0,1,2]): f,t,l=go(free,10); print(free,'too many',t,l)
if t==0:
    json.dump(dict(w,pl=10,cells=f['cells'],pistons=f['pistons']),open('out/check.json','w'))
