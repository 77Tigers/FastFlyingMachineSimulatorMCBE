"""Graphs picked blindly (designs on paper, spread over what the estimate says), each in short and in long builds: fair.py EXE OUT COUNT SHORT,SEEDS LONG,SEEDS LOG.."""
import sys,os,json,random; sys.path.append('../../../../tools'); import graphs,next_step
from concurrent.futures import ThreadPoolExecutor
exe,out,count=os.path.abspath(sys.argv[1]),sys.argv[2],int(sys.argv[3]); plan=[tuple(map(int,a.split(','))) for a in sys.argv[4:6]]; os.makedirs(out+'/flyers',exist_ok=True); rng=random.Random(3); T={}
for f in sys.argv[6:]:
    for r in graphs.rows_of(f):
        if r.get('name') in ('design','child') and 9<=r['size']<=13: T[r['text']]=r.get('expected')
T=list(T); rng.shuffle(T); E=[]
for t in T[:1500]:
    s=graphs.estimate(exe,graphs.parse(t))
    if s and 'text' in s['timing'] and 15.3<s['expected']<21.3: E.append((s['expected'],t))
bins=[[] for _ in range(6)]
for e,t in E: bins[int(e-15.3)].append((e,t))
print([len(b) for b in bins]); G=[x for b in bins for x in b[:count//6]]
B=graphs.Builders(exe,12); log=open(out+'/log.jsonl','a')
def one(j):
    i,steps,seed=j; e,t=G[i]; g=graphs.parse(t); f=f'{i}_{steps}_{seed}'; l=B.build(g,steps,seed,f'{out}/flyers/{f}',seconds=1500)
    log.write(json.dumps(dict(name='fair',number=i,size=len(g[0]),steps=steps,seed=seed,loads=l,expected=e,flyer=f+'.flyer' if l else None,text=t,moves=4,cycle=13))+'\n'); log.flush()
with ThreadPoolExecutor(12) as P: list(P.map(one,[(i,s,k) for s,n in reversed(plan) for k in range(1,n+1) for i in range(len(G))]))
B.close()
