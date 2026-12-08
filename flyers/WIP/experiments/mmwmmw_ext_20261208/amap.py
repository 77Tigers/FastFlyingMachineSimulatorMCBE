"""Allowed map for extra glue of the template body (with screw images), then BFS joins on the map."""
import time, collections
from join import errs, comps, NB6, G, add
PAD = 2
def allowed(tmpl, delta, n=5):
    xs = [p[0] for p in tmpl]; ys = [p[1] for p in tmpl]; zs = [p[2] for p in tmpl]
    box = [(x, y, z) for x in range(min(xs) - PAD, max(xs) + PAD + 1) for y in range(min(ys) - PAD, max(ys) + PAD + 1)
           for z in range(min(zs) - PAD, max(zs) + PAD + 1) if (x, y, z) not in tmpl]
    e0, d = errs(tmpl, delta, n)
    occ = set()
    for t in range(6):
        o, _ = d.state(d.instantiate(), t)
    ok = set()
    T = time.time()
    for p in box:
        t = dict(tmpl); t[p] = G
        e, _ = errs(t, delta, n)
        if not e: ok.add(p)
    return ok, time.time() - T

def steiner(tmpl, ok):
    cur = dict(tmpl)
    while True:
        cs = comps(cur)
        if len(cs) == 1: return cur
        cs.sort(key=len, reverse=True)
        best = None
        # shortest path between any two components (multi-source BFS from each)
        for i, A in enumerate(cs):
            prev = {p: None for p in A if cur[p] == G}
            q = collections.deque(prev)
            others = set().union(*[c for j, c in enumerate(cs) if j != i])
            found = None
            while q and not found:
                p = q.popleft()
                for d in NB6:
                    r = add(p, d)
                    if r in others and (cur.get(r) == G or cur.get(p, G) == G) and r not in A:
                        found = p; break
                    if r in prev or r in cur or r not in ok: continue
                    prev[r] = p; q.append(r)
            if found is not None:
                path = []
                p = found
                while p is not None and prev[p] is not None:
                    path.append(p); p = prev[p]
                if best is None or len(path) < len(best): best = path
        if best is None: return None
        for p in best: cur[p] = G
