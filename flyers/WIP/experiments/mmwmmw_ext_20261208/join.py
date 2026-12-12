"""Join a template body's cells into one connected body by greedy shortest paths through checker-clean cells."""
import collections, time
from nb import *

NB6 = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]

def errs(tmpl, delta, n=7, pb=None):
    d = chain(tmpl, delta, n, piston_bodies=pb or set(range(1, n - 1)))
    return d.check(), d

def comps(cells):
    cs = [p for p, v in cells.items() if v[0] in 'GR' or v[0] == 'O']
    glue = {p for p, v in cells.items() if v == G}
    seen, out = set(), []
    for s in cs:
        if s in seen: continue
        comp, q = {s}, [s]; seen.add(s)
        while q:
            p = q.pop()
            for d in NB6:
                r = add(p, d)
                if r in cells and r not in seen and (p in glue or r in glue):
                    seen.add(r); comp.add(r); q.append(r)
        out.append(comp)
    return out

def join(tmpl, delta, box=4, budget=4.0, n=7):
    t0 = time.time()
    base, _ = errs(tmpl, delta, n)
    if base: return None, base
    cache = {}
    def ok(p, cur):
        if p in cur: return False
        k = p
        if k not in cache:
            t = dict(cur); t[p] = G
            e, _ = errs(t, delta, n)
            cache[k] = not e
        return cache[k]
    cur = dict(tmpl)
    xs = [p[0] for p in cur]; ys = [p[1] for p in cur]; zs = [p[2] for p in cur]
    lo = (min(xs) - 1, min(ys) - box, min(zs) - box); hi = (max(xs) + 1, max(ys) + box, max(zs) + box)
    inb = lambda p: all(lo[i] <= p[i] <= hi[i] for i in range(3))
    while True:
        cs = comps(cur)
        if len(cs) == 1: return cur, []
        if time.time() - t0 > budget: return None, ['timeout', len(cs)]
        cs.sort(key=len, reverse=True)
        main = cs[0]; others = set().union(*cs[1:])
        # BFS from main through empty ok cells to any cell adjacent to another component
        prev = {p: None for p in main}; q = collections.deque(main); hit = None
        while q and hit is None:
            p = q.popleft()
            for d in NB6:
                r = add(p, d)
                if r in prev or not inb(r): continue
                if r in others and (cur.get(p) == G or cur.get(r) == G):
                    hit = (p, r); break
                if r in cur: continue
                if p not in main and cur.get(p) is None: pass
                if (p in main and cur[p] != G): continue    # leave sources only through glue... sources stick to glue only
                if not ok(r, cur): continue
                prev[r] = p; q.append(r)
        if hit is None: return None, ['no path', len(cs)]
        p = hit[0]
        while p is not None and p not in main:
            cur[p] = G; p = prev[p]
