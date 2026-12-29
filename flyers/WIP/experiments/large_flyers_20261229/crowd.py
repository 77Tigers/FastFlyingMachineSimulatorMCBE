"""Is a heavy back a crowded one? crowd.py EXE GOOD FLYER..: for builds of one graph, how full it is around the back and the segments that it pushes. Full: the part of the places within 1 or 2 steps of its glue that blocks of others take, pistons too, at the tick at which the file begins (where a piston is later depends on who carries it). A piston belongs to whoever it moves or may carry it. `partners` push or pull it, or are pushed or pulled by it, and have to be there; the `crowd` are all others. GOOD is the flyer to compare with. Rank correlations with the load; 'far' is the same for segments that are at least 4 pushes from the back."""
import collections, concurrent.futures, itertools, json, os, subprocess, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs
exe = os.path.abspath(sys.argv[1])
near = {r: [d for d in itertools.product(range(-r, r + 1), repeat=3) if 0 < sum(map(abs, d)) <= r] for r in (1, 2)}


def look(flyer):
    (words, arrows), loads = graphs.look(exe, flyer); world = json.loads(subprocess.run([exe, 'world', flyer], capture_output=True, text=True).stdout); n = len(words)
    if [sorted(m) for m in world['segments']] != [[t for t, c in enumerate(w) if c == '1'] for w in words]: return None  # numbered in another way
    friends = collections.defaultdict(set)
    for v, _, s in arrows: friends[v].add(s); friends[s].add(v)
    par = {v: s for v, k, s in arrows if k == 'push'}
    def deep(v): return 0 if v not in par else 1 + deep(par[v])
    cells = [(c[0], c[1], tuple(c[2:5])) for c in world['cells']]; out = {}
    at = {p: {s} for s, _, p in cells}
    for piston, place in zip(world['pistons'], world['at']): at[tuple(place)] = {piston['victim']} | {s for role in piston['roles'] for _, by in role['carry'] for s in by}
    for s in range(n):
        row = {}
        for r in near:
            full = collections.Counter(); own = {p for x, _, p in cells if x == s}
            round_ = {(p[0] + d[0], p[1] + d[1], p[2] + d[2]) for p in own for d in near[r]} - own; places = len(round_)
            for p in round_:
                if p in at: full['partners' if at[p] & (friends[s] | {s}) else 'crowd'] += 1
            row[r] = full['partners'] / places, full['crowd'] / places
        out[s] = dict(load=loads[s], deep=deep(s), full=row, own=sum(c[0] == s for c in cells))
    return flyer, max(loads), out


def rank(a, b):
    r = lambda x: np.array([np.mean([sorted(x).index(v), len(x) - 1 - sorted(x, reverse=True).index(v)]) for v in x])
    return np.corrcoef(r(list(a)), r(list(b)))[0, 1] if len(set(a)) > 1 and len(set(b)) > 1 else float('nan')


with concurrent.futures.ThreadPoolExecutor(12) as pool: found = [f for f in pool.map(look, {open(f, 'rb').read(): f for f in reversed(sys.argv[2:])}.values()) if f]; found.sort(key=lambda f: f[0] != sys.argv[2])
good, rest = found[0], found[1:]
print(len(rest), 'builds; the good one:', os.path.basename(good[0]))
def about(f, part): return [s for s in f[2].values() if (s['deep'] <= 1 if part == 'back' else s['deep'] == 0 if part == 'only the back' else s['deep'] >= 4)]
for part in ('only the back', 'back', 'far'):
    for r in near:
        val = lambda f, i: float(np.mean([s['full'][r][i] for s in about(f, part)])); load = lambda f: max(s['load'] for s in about(f, part))
        c = [val(f, 1) for f in rest]; p = [val(f, 0) for f in rest]; y = [load(f) for f in rest]; whole = [f[1] for f in rest]
        print(f'{part}, within {r}: crowd {np.median(c):.3f} (good one {val(good, 1):.3f}), partners {np.median(p):.3f} (good one {val(good, 0):.3f}) | rank correlation of the crowd with its load {rank(c, y):+.2f}, with the PL {rank(c, whole):+.2f}; of partners {rank(p, y):+.2f}, {rank(p, whole):+.2f}')
        if part == 'back':
            for l in sorted(set(whole)): print(f'      PL{l}: {sum(w == l for w in whole)} builds, crowd', round(float(np.median([a for a, w in zip(c, whole) if w == l])), 3))
