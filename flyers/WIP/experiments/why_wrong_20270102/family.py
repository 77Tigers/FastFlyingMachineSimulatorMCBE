"""Do a graph and its changed copy share the error of the estimate? And how wrong is it for graphs that walks on paper chose, against those that came from builds? family.py EXE LOG.."""
import sys,os,collections,numpy as np; sys.path.append('../../../../tools'); import graphs,next_step,judge_estimate as J
K=collections.defaultdict(list)
for f in sys.argv[2:]:
    R=[r for r in graphs.rows_of(f) if r.get('loads') and r.get('text') and r.get('graph')]; best={}; kind={}; par={}; text={}
    for r in R:
        y=next_step.level(r['loads']); best[r['graph']]=min(best.get(r['graph'],99),y); kind.setdefault(r['graph'],r['name']); text[r['graph']]=r['text']
        if r['name'] in('child','change') and r.get('parent'): par.setdefault(r['graph'],r['parent'])
    T=list(text); E=dict(zip(T,(J.expected(s) for s in J.ask(os.path.abspath(sys.argv[1]),[text[t] for t in T],12)))); sp=f"{R[0]['moves']}/{R[0]['cycle']}"
    for g in T:
        if E[g] is None: continue
        K[sp,'paper' if kind[g]=='design' else 'found'].append((E[g],best[g]))
        p=par.get(g)
        if p in best and E.get(p) is not None: K[sp,'pairs'].append((E[p]-best[p],E[g]-best[g],E[g]-E[p],best[g]-best[p]))
for (sp,k),v in sorted(K.items()):
    a=np.array(v)
    if len(a)<30: continue
    if k=='pairs': print(sp,f'{len(a)} changed copies: error of the copy against that of its parent: link {np.corrcoef(a[:,0],a[:,1])[0,1]:.2f}; change said against change built: link {np.corrcoef(a[:,2],a[:,3])[0,1]:.2f}')
    else: print(sp,k.ljust(6),f'{len(a):4} graphs: expected - built {np.median(a[:,0]-a[:,1]):+.2f}; the 10 that it likes best: built {np.sort(a[np.argsort(a[:,0])][:10,1]).round(1).tolist()}; the 10 lightest: expected - built {np.median((a[:,0]-a[:,1])[np.argsort(a[:,1])[:10]]):+.2f}')
