"""How much heavier than its parent does a changed graph come out, and who can tell? child.py OUT.jsonl LOG..  asks; child.py OUT.jsonl  tests (each log predicted from the others)"""
import collections, json, os, sys; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
EXE = os.path.join(ROOT, 'target/release/graph-construct.exe'); learned = next_step.Learned()
def ask(T):
    g = graphs.parse(T); o = graphs.estimate(EXE, g)
    if not o: return None
    L = o['loads']; A = [l.split() for l in graphs.text(g).splitlines() if l.startswith('arrow')]; seg = np.zeros(len(L))
    for a, q in zip(A, o['strain']): seg[int(a[1])] += q; seg[int(a[3])] += q
    return dict(level=next_step.level(L), pair=max(L[int(a[1])] + L[int(a[3])] for a in A) / 2, worst=float(np.sqrt(seg.max())), total=float(np.sqrt(seg.sum() / 2)), four=float((seg ** 2).sum() ** .25), three=float(np.sqrt(np.sort(seg)[-3:].sum())), arrow=float(max(o['strain']) ** .5), eight=float((seg ** 4).sum() ** .125), size=len(L), b2=float(np.log2(sum(2. ** x for x in L))), b3=float(np.log(sum(3. ** x for x in L)) / np.log(3)))
if len(sys.argv) > 2:
    out = open(sys.argv[1], 'w')
    for f in sys.argv[2:]:
        rows = [r for r in graphs.rows_of(f) if r.get('text')]; by, first, kids = collections.defaultdict(list), {}, []
        if not rows: continue
        for r in rows:  # `parent` is the name of a graph, or in older logs only its level: then the earlier graph with the fewest other arrows, as a child keeps the numbers of its parent
            T, L, parent = r['text'], r.get('loads'), r.get('parent'); name = r['graph'] if isinstance(r.get('graph'), str) else T; steps = r['kind'][1] if isinstance(r.get('kind'), list) else r.get('steps') or next_step.REFERENCE; mine = set(T.splitlines())
            if isinstance(parent, float):
                near = min(first, key=lambda n: len(first[n][1] ^ mine), default=None); parent = near if near and near != name and len(first[near][1] ^ mine) <= 12 else None
            if L:
                y = next_step.level(L) - float(learned.lighter(steps, len(L)))
                if name not in by and parent in by and parent != name: kids.append((T, first[parent][0], y - float(np.median(by[parent]))))
                by[name].append(y); first.setdefault(name, (T, mine))
        with ThreadPoolExecutor(14) as p: said = dict(zip(T := list({t for k in kids for t in k[:2]}), p.map(ask, T)))
        for a, b, d in kids:
            if said[a] and said[b]: out.write(json.dumps(dict(log='/'.join(f.split('/')[-3:-1]), d=d, parent=b[:0] or hash(b), **{k: said[a][k] - said[b][k] for k in said[a]})) + '\n')
        print(len(kids), f, flush=True)
    out.close()
R = [json.loads(l) for l in open(sys.argv[1])]; y = np.array([r['d'] for r in R]); g = np.array([r['log'] for r in R]); print(len(R), 'children; heavier by', y.mean().round(2), 'give or take', y.std().round(2))
for s in (['level'], ['pair', 'four'], ['b2'], ['b3'], ['b2', 'four'], ['b3', 'four'], ['b3', 'total'], ['b3', 'pair', 'four']):
    D = np.c_[np.array([[r[k] for k in s] for r in R]), np.ones(len(R))]; p = np.zeros(len(R))
    for q in set(g): p[g == q] = D[g == q] @ np.linalg.lstsq(D[g != q], y[g != q], rcond=None)[0]
    low = np.argsort(p)[:len(p) // 5]; print(f"{'+'.join(s):24} left over {np.sqrt(((p - y) ** 2).mean()):.3f}  correlation {np.corrcoef(p, y)[0, 1]:.2f}  best fifth by it: {y[low].mean():.2f} heavier, a tenth of those at {np.quantile(y[low], .1):.2f}", np.linalg.lstsq(D, y, rcond=None)[0].round(2))
