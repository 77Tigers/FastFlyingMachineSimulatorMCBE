"""Where the best-case estimate misses on banked flyers (up to PL40, two resting slots): splits the heaviest segment into pistons, glue and power.
python flyers/WIP/experiments/pl_from_graph_20261214/where_it_misses.py   (repo root, needs target/pl_facts.json from gather.mjs)"""
import json,sys,re,numpy as np
sys.path.insert(0,"flyers/WIP/experiments/pl_from_graph_20261214")
from old_model import lengths
R=[];W=[]
for f in json.load(open('target/pl_facts.json')):
    n=f['nodes'];mv=[q['moves'] for q in n]
    if len(n)<2 or not f['edges'] or np.ptp(mv)>1e-6: continue
    rest=max(len(r) for q in n for r in re.findall(r'\.+',q['word']*2))
    real=max(q['load'] for q in n)
    if rest<5 or real>40: continue
    m,c=mv[0],f['cycle'];E=f['edges']
    r=lengths(len(n),[(e['src'],e['dst'],1 if e['kind']=='push' else -1,e['moves']) for e in E],m,c,None,1)
    nb=[set() for _ in n];pis=[0]*len(n)
    for e in E:
        if e['src']!=e['dst']: nb[e['src']].add(e['dst']);nb[e['dst']].add(e['src'])
        pis[e['dst']]+=e['pistons']
    j=max(range(len(n)),key=lambda i:n[i]['load']);q=n[j];L=q['hi'][0]-q['lo'][0]+1;pl=r['length'][j]
    need=r['pistons'][j];gp=2*m+m*(pl>1)
    R.append((real-r['pl'],f['file'][:42],round(10*m/c,2),real,r['pl'],q['joint'],q['pistons']-need,q['cells']+q['other']-gp,q['cells'],q['other'],L,pl,q['columns'],len(nb[j])))
    W+=[(len(nb[i]),n[i]['cells']+n[i]['other']-2*m-m*(r['length'][i]>1),n[i]['pistons']-r['pistons'][i],n[i]['columns'],m) for i in range(len(n)) if n[i]['joint']==1]
print('miss file bps real best | heaviest seg: joint, pistons over, glue+power over, (cells, power), len real/pred, columns, neighbours')
for x in sorted(R): print(*[round(float(v),1) if isinstance(v,(float,np.floating)) else v for v in x])
W=np.array(W,float)
print('neighbours: n, glue+power over, pistons over, columns')
for k in range(1,9):
    s=W[W[:,0]==k]
    if len(s): print(k,len(s),s[:,1].mean().round(2),s[:,2].mean().round(2),s[:,3].mean().round(1))
