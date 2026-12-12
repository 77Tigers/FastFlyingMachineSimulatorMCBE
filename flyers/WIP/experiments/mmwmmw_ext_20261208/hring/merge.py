"""Merge same-word helper bodies of v1_s3.pkl into one body per word through cells behind the ring.
For each word: Steiner-ish join (repeated BFS from the growing tree to the nearest unjoined helper) over cells that
are free at every slot start (occupancy screen), then the checker; cells that cause errors are banned and the BFS
reruns.  Box: x <= XB (behind the ring)."""
import sys, pickle, pathlib, copy, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from drive import E

VERB = '-v' in sys.argv
def occ_all(d):
    P = d.instantiate(); return [d.state(P, t)[0] for t in range(6)]

def free(d, occ, word_D, c0, me):
    for t in range(6):
        p = sx(c0, word_D[t])
        o = occ[t].get(p)
        if o and o[1] not in me: return False
    return True

def join(d, names, newname, xmin=-12, budget=5.0, mat=None):
    t0 = time.time()
    b0 = d.bodies[names[0]]
    w, D = b0.word, b0.D
    mat = mat or b0.mat
    d2 = copy.deepcopy(d)
    cells = set()
    for n in names:
        cells |= set(d2.bodies[n].cells); del d2.bodies[n]
    d2.body(newname, w, mat)
    for c in cells: d2.glue(newname, c)
    base = set(E(d))
    occ = occ_all(d2)
    ban = set()
    groups = [set(d.bodies[n].cells) for n in names]
    tree = set(groups[0]); todo = groups[1:]
    while todo and time.time() - t0 < budget:
        # BFS from tree to any cell of any todo group
        targets = {c: i for i, g in enumerate(todo) for c in g}
        prev = {c: None for c in tree}; q = list(tree); hit = None
        while q and hit is None:
            nq = []
            for c in q:
                for n in nb(c):
                    if n in prev or n in ban: continue
                    if not (xmin <= n[0] <= max(x for x, _, _ in cells)): continue
                    if n in targets: prev[n] = c; hit = n; break
                    if not free(d2, occ, D, n, {newname}): continue
                    prev[n] = c; nq.append(n)
                if hit: break
            q = nq
        if hit is None: return None, 'no path'
        path = []; c = prev[hit]
        while c is not None and c not in tree: path.append(c); c = prev[c]
        d3 = copy.deepcopy(d2)
        for c in path: d3.glue(newname, c)
        bad = set(E(d3)) - base
        if bad:
            if VERB: print('   path', len(path), sorted(bad)[:2])
            # ban path cells that appear in errors (or all of them)
            ban |= set(path); continue
        d2 = d3; occ = occ_all(d2)
        g = todo.pop(targets[hit]); tree |= g | set(path)
    if todo: return None, 'budget'
    return d2, len(d2.bodies[newname].cells)

if __name__ == '__main__':
    d = pickle.load(open(sys.argv[1], 'rb'))
    sys.argv = [a for a in sys.argv if a != '-v']
    groups = {}
    for n, b in d.bodies.items():
        if n.startswith('X'): continue
        groups.setdefault(''.join('m' if x else 'w' for x in b.word), []).append(n)
    for w, ns in groups.items():
        if len(ns) < 2: print(w, ns, 'single'); continue
        for m in 'SH':
            r, info = join(d, ns, 'W_' + w, mat=m)
            print(w, m, ns, info)
            if r is not None: break
        if r is not None: d = r
    print('errors', len(d.check())); d.report()
    pickle.dump(d, open(sys.argv[2], 'wb'))
