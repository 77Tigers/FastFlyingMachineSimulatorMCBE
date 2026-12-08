"""connect stray glue components of an annealed state by short paths (all simple paths <= K empty cells), checker-scored.
python patch.py LAYOUT STATE.pkl K"""
import sys, pickle, itertools, subprocess, pathlib
import layouts, anneal
from spacetime import nb
name, st, K = sys.argv[1], sys.argv[2], int(sys.argv[3])
d = pickle.load(open(st, 'rb'))
a = anneal.Anneal(getattr(layouts, name)(), d, 99, 0)
state = {b: dict(d.bodies[b].cells) for b in d.bodies}
def score(s):
    dd = a.design(s); return len(dd.check(a.P)), dd
for b in state:
    comps = a.comps(state[b])
    if len(comps) < 2: continue
    comps.sort(key=len); small, rest = comps[0], set().union(*comps[1:])
    occupied = set(state[b])
    best = None
    def paths(cur, path):
        if len(path) > K: return
        for q in nb(cur):
            if q in rest and path: yield list(path); continue
            if q in rest and not path: yield []; continue
            if q in occupied or q in path or q not in a.box[b]: continue
            yield from paths(q, path + [q])
    seen = set()
    for c in small:
        for p in paths(c, []):
            key = frozenset(p)
            if key in seen: continue
            seen.add(key)
            s2 = dict(state); s2[b] = dict(state[b]); s2[b].update({q: ('G',) for q in p})
            e, _ = score(s2)
            if best is None or e < best[0]: best = (e, p)
    print(b, 'stray', sorted(small), 'best path', best, flush=True)
    if best: state[b].update({q: ('G',) for q in best[1]})
e, dd = score(state)
print('final errors', e, dd.check(a.P)[:6], 'comps', [len(a.comps(state[b])) for b in state])
mx = dd.report()
if e == 0 and all(len(a.comps(state[b])) == 1 for b in state):
    exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
    for t in range(6):
        fp = pathlib.Path('out') / f'{name}_patch_L{mx}_s{t}.flyer'; dd.to_flyer(t, limit=mx).save(fp)
        res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
        print('sim', t, ' '.join(w for w in res.stdout.split() if w.startswith(('distance', 'extension_failures'))), flush=True)
