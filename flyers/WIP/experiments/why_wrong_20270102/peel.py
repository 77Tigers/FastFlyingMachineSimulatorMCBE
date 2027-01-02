"""Takes the segments that move nobody off a graph, one after the other (the last one of the longest way first), and builds all that is left each time: is the estimate wrong about the core or about what hangs on it?
peel.py EXE OUT STEPS SEEDS LOG GRAPH.."""
import sys,os,json,collections; sys.path.append('../../../../tools'); import graphs,next_step
from concurrent.futures import ThreadPoolExecutor
exe,out,steps,seeds=os.path.abspath(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); os.makedirs(out+'/flyers',exist_ok=True)
T=[json.loads(l) for l in open(sys.argv[5])]; J=[]
def far(g):
    near=collections.defaultdict(set)
    for v,_,s in g[1]: near[v].add(s); near[s].add(v)
    return near
for name in sys.argv[6:]:
    g=graphs.parse(next(r['text'] for r in T if r['graph'].startswith(name)))
    while True:
        said=graphs.estimate(exe,g)
        if not said or 'text' not in said['timing']: print(name,len(g[0]),'no timing'); break
        J.append((name,g,said)); busy={s for _,_,s in g[1]}; near=far(g); leaf=[i for i in range(len(g[0])) if i not in busy]
        if not leaf: break
        def chain(i):  # how long the way is that ends here
            n,last=0,None
            while True:
                by=[s for v,k,s in g[1] if v==i and k=='push']; 
                if len(near[i])>2 or len(set(by))!=1: return n
                i,last,n=by[0],i,n+1
                if n>len(g[0]): return n
        gone=max(leaf,key=chain); new=[i for i in range(len(g[0])) if i!=gone]; to={o:n for n,o in enumerate(new)}
        g=([g[0][i] for i in new],{(to[v],k,to[s]):n for (v,k,s),n in g[1].items() if gone not in(v,s)})
        if not g[1] or any(sum(n for (v,_,_),n in g[1].items() if v==i)!=w.count('1') for i,w in enumerate(g[0])): break
B=graphs.Builders(exe,12); log=open(out+'/log.jsonl','a')
def one(j):
    k,seed=j; name,g,said=J[k]; f=f'{name}_{len(g[0])}_{steps}_{seed}'; l=B.build(g,steps,seed,f'{out}/flyers/{f}',seconds=1500)
    log.write(json.dumps(dict(name='peel',of=name,size=len(g[0]),steps=steps,seed=seed,loads=l,expected=said['expected'],flyer=f+'.flyer',text=graphs.text(g),moves=4,cycle=13))+'\n'); log.flush(); return k,next_step.level(l) if l else 99
D=collections.defaultdict(list)
with ThreadPoolExecutor(12) as P:
    for k,y in P.map(one,[(k,s) for s in range(1,seeds+1) for k in range(len(J))]): D[k].append(y)
B.close()
for k,(name,g,said) in enumerate(J): v=sorted(D[k]); print(name,len(g[0]),f"expected {said['expected']:.2f} built {v[0]:.2f} middle {v[len(v)//2]:.2f} | off {said['expected']-v[len(v)//2]:+.2f}",flush=True)
