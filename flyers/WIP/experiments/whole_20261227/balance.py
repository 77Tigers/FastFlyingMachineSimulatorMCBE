"""Graphs in which every segment gives as many moves as it gets and nobody has to reach: balance.py MOVES CYCLE SEGMENTS TRIES SECONDS [OUT_PREFIX]
"What would I be forced to do for a really low push limit?" The pistons of a flyer ride on its segments: together they carry as many as they get moves. So near the lowest PL nobody carries more than the others. And a segment only stays small if everybody that it moves is where the piston needs it.
Each arrow has a natural distance (`ahead` of `graph-construct options`). The solver (CP-SAT) gives every segment a word, a place along the flight, and somebody for each of its moves, so that all arrows have their natural distance, or as few blocks beside it as possible. Then as few different partners as possible.
Loops are not asked for and not forbidden."""
import os, random, sys, time; from collections import defaultdict
from ortools.sat.python import cp_model
from ladders import options
def arrows(m, c, even=True):
    """(word of the source, word of the victim, push or pull, tick) -> how far the victim is ahead of the source at the start of the cycle. Words with moves right after each other only."""
    words, by = options(m, c); words = [w for w in words if any(tuple(sorted((s + 2 * i) % c for i in range(m))) == w for s in range(0, c, 2))] if even else words; done = lambda w, t: sum(x < t for x in w); out = defaultdict(set)
    for (x, y, kind), at in by.items():
        if x in words and y in words:
            for t, a in at.items(): out[x, y, kind, t] |= {ahead - (done(y, t) - done(x, t)) for ahead in a}
    return words, out
def solve(m, c, n, seed, seconds, spare=0, reach=2):
    """None, or (blocks of reach, words, places, [(victim, push or pull, source, tick)]). spare: how many moves more than m one may give."""
    words, by = arrows(m, c); M = cp_model.CpModel(); W = range(len(words)); N = range(n); H = 4 * n; is_ = [[M.new_bool_var('') for _ in W] for _ in N]; place = [M.new_int_var(0, H, '') for _ in N]; reaches, partner, used = [], [], defaultdict(list); rnd = random.Random(seed)
    for i in N: M.add_exactly_one(is_[i])
    M.add(place[0] == H // 2); M.add(is_[0][0] == 1); gives = defaultdict(list); kinds = defaultdict(list)
    for (x, y, kind, t), ds in by.items():
        for d in ds: kinds[words.index(y), t].append((words.index(x), kind, d))
    for v in N:
        for y in W:
            for t in words[y]:
                ways = []
                for x, kind, d in kinds[y, t]:
                    for s in N:
                        if s == v: continue
                        for r in range(-reach, reach + 1):
                            b = M.new_bool_var(''); ways.append(b); M.add_implication(b, is_[s][x]); M.add_implication(b, is_[v][y]); M.add(place[v] - place[s] == d + r).only_enforce_if(b); gives[s].append(b); used[v, kind, s].append((b, t))
                            if r: reaches.append(b * abs(r))
                M.add(sum(ways) == is_[v][y])
    for s in N: M.add(sum(gives[s]) <= m + spare)
    pair = defaultdict(list)
    for (v, kind, s), bs in used.items():
        p = pair[min(v, s), max(v, s)]; p += [b for b, _ in bs]
    for bs in pair.values():
        p = M.new_bool_var(''); M.add_max_equality(p, bs); partner.append(p * (10 + rnd.randint(0, 3)))
    # One flyer, not two: everybody is reached from segment 0 along arrows that carry a flow.
    flow = []; into = defaultdict(list); away = defaultdict(list)
    for (a, b), bs in pair.items():
        for x, y in ((a, b), (b, a)): f = M.new_int_var(0, n, ''); M.add(f <= n * sum(bs)); into[y].append(f); away[x].append(f)
    for i in N: M.add(sum(into[i]) - sum(away[i]) == (1 if i else 1 - n))
    M.minimize(100 * sum(reaches) + sum(partner)); S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = seconds; S.parameters.num_workers = 6; S.parameters.random_seed = seed; how = S.solve(M)
    if how not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None if how == cp_model.UNKNOWN else 'none'
    return sum(S.value(r) for r in reaches), [next(words[x] for x in W if S.value(is_[i][x])) for i in N], [S.value(p) for p in place], [(v, kind, s, t) for (v, kind, s), bs in used.items() for b, t in bs if S.value(b)]
def text(c, words, moves):
    count = defaultdict(int)
    for v, kind, s, _ in moves: count[v, kind, s] += 1
    return '\n'.join(['word ' + ''.join('1' if t in w else '0' for t in range(c)) for w in words] + [f'arrow {v} {k} {s} {n}' for (v, k, s), n in count.items()]) + '\n'
if __name__ == '__main__':
    m, c, n, tries, seconds = map(int, sys.argv[1:6])
    for seed in range(1, tries + 1):
        t = time.time(); got = solve(m, c, n, seed, seconds)
        if not got or got == 'none': print(n, seed, 'no such graph' if got else 'time up', round(time.time() - t), flush=True); continue
        print(n, seed, 'reach', got[0], 'partners', len({(min(v, s), max(v, s)) for v, _, s, _ in got[3]}), 'only pulled', sum(all(k == 'pull' for v, k, _, _ in got[3] if v == i) for i in range(n)), 'only pushed', sum(all(k == 'push' for v, k, _, _ in got[3] if v == i) for i in range(n)), f'{time.time() - t:.0f} s', flush=True)
        if len(sys.argv) > 6: open(f'{sys.argv[6]}_{n}_{seed}.t', 'w').write(text(c, got[1], got[3]))
