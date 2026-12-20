"""Find a carry graph of flat segments under a push limit, by choosing its arrows with the timing already fixed.

    python tools/graph_search.py MOVES CYCLE PL [--levels 8] [--max 16] [--rests 1] [--even] [--any] [--budget 5]

A segment type is a word (when it moves) and a place along the flight; for every pair of types graph-construct options
knows which pushes and pulls are possible.  The program picks how many segments of every type there are, whether each
of their moves is a push or a pull, and who brings the piston, so that nobody weighs more than PL by the rules of
tools/src/construct/estimate.rs (glue, redstone, pistons at each move, power for the others), with as few segments as possible.
'impossible' is a proof for flat segments (length 1) of these words and that many levels, not for longer ones.
--any stops at the first answer, which helps when the smallest takes too long.
The answer is printed as arrows for the graph editor; tools/graph_pl.mjs checks it."""
import itertools, json, os, subprocess, sys, time
from collections import defaultdict
from ortools.sat.python import cp_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def blocks(p, q): return max(2 * p - 1, q) + (-(-p // 2) if p > 1 else 0)


def search(data, pl, levels=8, most=16, budget=5.0, smallest=True):
    m, C, words = data['m'], data['C'], data['words']
    M = cp_model.CpModel()
    # Arrows may never link even and odd ticks: then one of the two is enough.
    odd = [w.index('m') % 2 for w in words]
    if C % 2 == 0 and all(odd[o['x']] == odd[o['y']] for o in data['options']):
        keep = {i: j for j, i in enumerate(i for i in range(len(words)) if not odd[i])}
        words = [words[i] for i in keep]
        data = dict(data, options=[dict(o, x=keep[o['x']], y=keep[o['y']], power=[dict(p, z=keep[p['z']]) for p in o['power'] if p['z'] in keep]) for o in data['options'] if o['y'] in keep])
    ticks = [[t for t in range(C) if w[t] == 'm'] for w in words]
    # A kind of segment: word, place, and the set of its moves that are pushes.
    kinds = [(w, x, s) for w in range(len(words)) for x in range(levels) for k in range(m + 1) for s in itertools.combinations(ticks[w], k)]
    n = {k: M.NewIntVar(0, most, '') for k in kinds}
    total = sum(n.values()); M.Add(total <= most); M.Add(total >= 1)
    into = defaultdict(list)
    for o in data['options']: into[o['y'], o['t'], o['kind']].append(o)
    needs = defaultdict(list)   # (word, place of the power block) that can power a piston -> how many such pistons
    rides, power, arrows = defaultdict(list), defaultdict(list), []
    by_place = defaultdict(list)
    for k in kinds: by_place[k[0], k[1]].append(k)
    for k in kinds:
        w, x, s = k
        for t in ticks[w]:
            kind = 'push' if t in s else 'pull'; got = []
            for o in into[w, t, kind]:
                sx = x - o['ahead']
                if not 0 <= sx < levels: continue
                alone = kind == 'pull' or len(s) == 1
                if not alone and (o['own'] is None or any(r not in s for r in o['own'])): continue
                if alone and not o['power']: continue
                v = M.NewIntVar(0, most, ''); got.append(v); arrows.append((o, k, v))
                # who of that type and place brings it
                src = [M.NewIntVar(0, most, '') for _ in by_place[o['x'], sx]]; M.Add(sum(src) == v)
                for c, u in zip(by_place[o['x'], sx], src):
                    for r in o['byX']: rides[c, r].append(u)
                    arrows[-1] += ((c, u),)
                for r in o['byY']: rides[k, r].append(v)
                if alone:
                    needs[tuple(sorted((p['z'], x + p['ahead']) for p in o['power']))].append(v)
            M.Add(sum(got) == n[k])
    for zs, vs in needs.items():
        at = [(c, M.NewIntVar(0, most, '')) for c in kinds if any(c[0] == z and abs(c[1] - at_x) <= 1 for z, at_x in zs)]
        M.Add(sum(u for _, u in at) == sum(vs))
        for c, u in at: power[c].append(u)
    for k in kinds:
        room = pl - blocks(len(k[2]), m - len(k[2]))
        for t in ticks[k[0]]: M.Add(sum(rides[k, t]) + sum(power[k]) <= room * n[k])
    M.Add(sum(v for k, v in n.items() if k[1] == 0) >= 1)
    if smallest: M.Minimize(total)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget; s.parameters.num_workers = 16
    st = s.Solve(M)
    if st == cp_model.INFEASIBLE: return 'impossible', None
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return 'no answer', None
    segs, names = {}, iter('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')
    for k in sorted(kinds, key=lambda k: k[1]): segs[k] = [next(names) for _ in range(s.Value(n[k]))]
    # Deal the arrows out evenly among equal segments.
    load, made, need = defaultdict(int), defaultdict(int), []
    for a in arrows:
        o, k = a[0], a[1]
        for c, u in a[3:]: need += [(o, k, c)] * s.Value(u)
    free = defaultdict(list)
    for o, k, c in need: free[k, o['t']].append((o, c))
    for (k, t), opts in free.items():
        for name, (o, c) in zip(segs[k], opts):
            who = min(segs[c], key=lambda b: (load[b], (b, name, o['kind']) not in made)); load[who] += 1
            made[who, name, o['kind']] += 1
    return ('best' if st == cp_model.OPTIMAL else 'found'), dict(
        segments=[(name, words[k[0]], k[1], len(k[2])) for k in kinds for name in segs[k]],
        arrows=[f"{a}{'>' if kind == 'push' else '<'}{b} {c}" for (a, b, kind), c in made.items()])


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    m, C, pl = map(int, a[:3]); t = time.time()
    data = json.loads(subprocess.run([os.environ.get('GC', os.path.join(ROOT, 'target', 'release', 'graph-construct')), 'options', str(m), str(C), str(opt('--rests', 1)), 'even' if '--even' in a else 'all'], capture_output=True, check=True, text=True).stdout)
    status, got = search(data, pl, opt('--levels', 8), opt('--max', 16), opt('--budget', 5.0), '--any' not in a)
    print(f"{10 * m / C:.2f} bps, PL{pl}: {status}" + (f", {len(got['segments'])} segments" if got else '') + f"  ({len(data['words'])} words, {len(data['options'])} options, {time.time() - t:.1f} s)")
    if got:
        for name, w, x, p in got['segments']: print(f'  {name} {w} place {x}  pushed {p}, pulled {m - p}')
        print('  ' + json.dumps(dict(arrows=got['arrows'], cycle=C)))
