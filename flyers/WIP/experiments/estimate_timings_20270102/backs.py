"""How do the backs of light flyers look? backs.py LEVEL LOG..   Per graph with a flyer up to LEVEL: where a segment pushes two others for the first time, how many ticks the second chain is behind the first, and how long the chains are of which every segment pulls the one behind it twice."""
import sys,collections
sys.path.append('../../../../tools'); import graphs,next_step
cap=float(sys.argv[1]); best={}
for f in sys.argv[2:]:
    for r in graphs.rows_of(f):
        if r.get('loads') and r.get('text') and r.get('moves')==4 and r.get('cycle')==13:
            y=next_step.level(r['loads'])
            if y<=cap and y<best.get(r['text'],99): best[r['text']]=y
def phase(w):
    """(rhythm, tick at which it begins)"""
    k=min(range(len(w)),key=lambda k:w[k:]+w[:k]); return w[k:]+w[:k],k
forks=collections.Counter(); forksat=collections.defaultdict(list); twice=collections.Counter(); roots=collections.Counter(); T=[]
for t,y in best.items():
    W,A=graphs.parse(t); c=len(W[0]); push=collections.defaultdict(dict); pull=collections.defaultdict(dict)
    for (v,k,s),n in A.items(): (push if k=='push' else pull)[s][v]=n
    pushed={v for v,k,_ in A if k=='push'}; root=[v for v in range(len(W)) if v not in pushed]; roots[len(root)]+=1
    # distance from the roots along pushes
    d={r:0 for r in root}; q=list(root)
    for a in q:
        for b in push[a]:
            if b not in d: d[b]=d[a]+1; q.append(b)
    fork=sorted((d.get(s,9),s) for s in push if len(push[s])>1)
    if fork:
        s=fork[0][1]; a,b=sorted(push[s],key=lambda v:-push[s][v])[:2]; pa,pb=phase(W[a]),phase(W[b]); gap=(pb[1]-pa[1])%c; gap=min(gap,c-gap); forks[gap,pa[0]==pb[0]]+=1; forksat[gap,pa[0]==pb[0]].append(y)
    # chains of double pulls: s pushes v and v pulls s at least twice
    nxt={s:[v for v in push[s] if A.get((s,'pull',v),0)>=2] for s in range(len(W))}
    def run(s,seen=()): return max([1+run(v,(*seen,s)) for v in nxt[s] if v not in seen and v!=s] or [0])
    n=max(run(s) for s in range(len(W))); twice[n]+=1; T.append((y,n))
print(len(best),'graphs; segments that nobody pushes:',dict(roots))
print('first fork: how far apart the two chains begin, same rhythm?'); [print('  ',k,n,'graphs, lightest',round(min(forksat[k]),2)) for k,n in forks.most_common()]
print('longest chain of double pulls:',{k:(twice[k],round(min(y for y,n in T if n==k),2)) for k in sorted(twice)})
