"""Which core a flyer has: a short name for its segments with more than two partners and those they are linked to, with their words and links, wherever the clock starts. The ladders do not count. cores.py MOVES/CYCLE FLYER.."""
import hashlib, sys
from thin import graphs, EXE, partners
def core(S, inner):
    w, m = inner; n = len(w); p = partners(n, m); keep = {v for v in range(n) if len(p[v]) > 2}; keep |= {x for v in keep for x in p[v]}; W = [S.words[x] for x in w]; names = []
    for turn in range(0, S.cycle, 2):
        name = {v: W[v][turn:] + W[v][:turn] for v in keep}
        for _ in range(5): name = {v: hashlib.md5(repr((name[v], sorted(('by', k, name[s]) for (x, t), (k, s) in m.items() if x == v and s in keep), sorted(('to', k, name[x]) for (x, t), (k, s) in m.items() if s == v and x in keep))).encode()).hexdigest()[:8] for v in keep}
        names.append(repr(sorted(name.values())))
    return hashlib.md5(min(names).encode()).hexdigest()[:8]
if __name__ == '__main__':
    S = graphs.Space(EXE, *map(int, sys.argv[1].split('/')))
    for f in sys.argv[2:]: g, loads = graphs.look(EXE, f); print(core(S, S.inner(g)), max(loads), loads.count(max(loads)), f)
