"""DFS over module candidates with conflict-directed backjumping on joint carrier cores.  < 5 s per run.
   python d6bj.py ORDER [skip-json]   (skip: {module: n} skips the first n candidates of that module)"""
import sys, time, json
from d6j2 import load, okpair, fullok
from d6joint2 import joint, COST
import os
CMAX = float(os.environ.get('CMAX', '1e9'))
T = time.time()
order = sys.argv[1].split(',')
skip = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
db = load()
class Jump(Exception):
    def __init__(self, mods): self.mods = mods
leaves = [0]; BEST = [1e18, None]
def rec(k, sel):
    if time.time() - T > 3.9: raise TimeoutError
    if k == len(order):
        leaves[0] += 1
        if os.environ.get('D6JL'):
            from d6jl import jointL
            ok, res, L = jointL([s[1] for s in sel], budget=float(os.environ.get('D6JLB', '0.3')), Lmax=int(os.environ.get('D6JL')))
            if ok: COST[0] = L
            if not ok: res = set(order) if ok is None else res
            if ok is False: ok = None
        else: ok, res = joint([s[1] for s in sel], budget=1.0)
        if ok and COST[0] > CMAX:
            print('leaf', [s[0] for s in sel], 'cost', COST[0]); raise Jump(set(order))
        if ok and os.environ.get('BJALL'):
            if COST[0] < BEST[0]: BEST[:] = [COST[0], [s[1] for s in sel]]; print('better', COST[0], flush=True)
            raise Jump({order[-1]})
        if ok:
            print('FOUND', COST[0], [s[1] for s in sel]); print('carriers', len(res)); raise StopIteration
        bad = {n.rstrip("'") for n, t in res} if ok is False else set(order)
        print('leaf', [s[0] for s in sel], 'core', res if ok is False else ok)
        raise Jump(bad)
    m = order[k]
    for i, (sc, mod) in enumerate(db['cand'][m]):
        if i < skip.get(m, 0): continue
        if not all(okpair(db, order[t], sel[t][0], m, i) for t in range(k)): continue
        if not fullok([s[1] for s in sel] + [mod], light=True): continue
        sel.append((i, mod))
        try: rec(k + 1, sel)
        except Jump as J:
            sel.pop()
            if m not in J.mods: raise
            continue
        sel.pop()
    raise Jump({order[t] for t in range(k)})
try: rec(0, [])
except StopIteration: pass
except TimeoutError: print('timeout', leaves[0], 'leaves')
except Jump: print('exhausted', leaves[0], 'leaves')
print(round(time.time() - T, 1))
if BEST[1]: print('BEST', BEST[0], BEST[1])
