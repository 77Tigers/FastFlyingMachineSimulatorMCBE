"""Which core a flyer has: a short name for what is left of its graph when all that only hangs on it is taken off, end by end (ladders, forks, branches), with words and links, wherever the clock starts. cores.py MOVES/CYCLE FLYER..: name, segments in it, PL, how many are that heavy"""
import collections, hashlib, sys
from thin import graphs, EXE
def loop(n, m):
    """The segments that are left."""
    near = collections.defaultdict(set); [(near[v].add(s), near[s].add(v)) for (v, t), (k, s) in m.items()]; keep = set(range(n))
    while ends := {v for v in keep if len(near[v] & keep) < 2}: keep -= ends
    return keep
def core(S, inner):
    w, m = inner; keep = loop(len(w), m); W = [S.words[x] for x in w]; names = []; links = collections.Counter((v, k, s) for (v, t), (k, s) in m.items() if v in keep and s in keep)
    for turn in range(0, S.cycle, 2 - S.cycle % 2):  # an odd cycle has words at odd times too
        name = {v: W[v][turn:] + W[v][:turn] for v in keep}
        for _ in range(6): name = {v: hashlib.md5(repr((name[v], sorted(('by', k, c, name[s]) for (x, k, s), c in links.items() if x == v), sorted(('to', k, c, name[x]) for (x, k, s), c in links.items() if s == v))).encode()).hexdigest()[:8] for v in keep}
        names.append(repr(sorted(name.values())))
    return hashlib.md5(min(names).encode()).hexdigest()[:8]
if __name__ == '__main__':
    S = graphs.Space(EXE, *map(int, sys.argv[1].split('/')))
    for f in sys.argv[2:]: g, loads = graphs.look(EXE, f); i = S.inner(g); print(core(S, i), len(loop(len(i[0]), i[1])), max(loads), loads.count(max(loads)), f)
