"""Cores without a loop of pushes only: no_push_loop.py EXE OUT SECONDS STEPS SEED SEGMENTS GIVES [loops] [WORDS]   In a loop of pushes somebody has to reach all the way back, and that is glue that only connects. Here the solver
writes the graphs: random words (or WORDS, like A0,A2,K4,.. to which it adds random ones), every move made by one that can, no loop of pushes only, everything in one big loop with pulls, nobody makes more than GIVES moves for
others, the rest at random. With `loops` loops of pushes are allowed, to compare. A line of JSON per graph in OUT/log.jsonl."""
import sys, os, re, json, random, time, collections, subprocess
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
args, sys.argv = sys.argv, sys.argv[:1] + [sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]]
import cores as C, riders_bound as R
sys.argv = args  # the processes that write graphs start with these
from ortools.sat.python import cp_model
sizes = list(map(int, args[6].split(','))); gives = int(args[7]); loops = 'loops' in args[8:]; given = next((a.split(',') for a in args[8:] if a != 'loops'), [])
def write(job):
    seed, does = job; rng = random.Random(seed); n = rng.choice(sizes); words = [C.word(w[0], int(w[1:])) for w in given]; words += [rng.choice(C.WORDS) for _ in range(n - len(words))]
    M = cp_model.CpModel(); use = {}; rank = [M.new_int_var(0, n - 1, '') for _ in range(n)]; arc = collections.defaultdict(list)
    for v in range(n):
        for t in (t for t, b in enumerate(words[v]) if b == '1'):
            can = [(k, s) for s in range(n) if s != v for k, at in does[words[v], words[s]] if at == t]
            if not can: return None
            for k, s in can: use[v, t, k, s] = M.new_bool_var(''); arc[s, v].append(use[v, t, k, s])
            M.add_exactly_one(use[v, t, k, s] for k, s in can)
    for (v, t, k, s), b in use.items():
        if k == 'push' and not loops: M.add(rank[s] < rank[v]).only_enforce_if(b)
    for s in range(n): M.add(sum(b for (_, _, _, x), b in use.items() if x == s) <= gives); M.add(sum(b for (_, _, _, x), b in use.items() if x == s) >= 1)
    # everything hangs together: a flow from segment 0 to all others, and one back
    for back in (0, 1):
        flow = {}
        for (s, v), bs in arc.items():
            f = flow[(v, s) if back else (s, v)] = M.new_int_var(0, n, ''); M.add(f <= n * sum(bs))
        for x in range(n): M.add(sum(f for (a, b), f in flow.items() if b == x) - sum(f for (a, b), f in flow.items() if a == x) == (1 if x else 1 - n))
    # few different partners are easier to build, and besides that anything
    M.minimize(sum(rng.randrange(10) * b for b in use.values())); S = cp_model.CpSolver(); S.parameters.num_workers = 1; S.parameters.max_time_in_seconds = 3; S.parameters.random_seed = seed
    if S.solve(M) not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    arrows = collections.Counter((v, k, s) for (v, t, k, s), b in use.items() if S.value(b)); graph = words, [(v, k, s, c) for (v, k, s), c in sorted(arrows.items())]
    bound = R.bound(*graph, 2); return (graph, bound) if bound else None
if __name__ == '__main__':
    os.makedirs(C.out, exist_ok=True); end = time.time() + C.seconds; count = collections.Counter(); got = []
    with ThreadPoolExecutor(12) as pool: does = dict(pool.map(C.table, [(a, b) for a in C.WORDS for b in C.WORDS]))
    with ProcessPoolExecutor(6) as writers, ThreadPoolExecutor(8) as pool, open(f'{C.out}/log.jsonl', 'a') as log:
        i = C.seed * 100000
        while time.time() < end:
            new = [g for g in writers.map(write, [(i + k, does) for k in range(96)]) if g]; count['drawn'] += 96; count['graphs'] += len(new)
            for r in pool.map(lambda j: C.build(i + j[0], *j[1]), enumerate(new)): count['built'] += bool(r['loads']); log.write(json.dumps(r) + '\n'); got.append(r)
            i += 96
    good = sorted((r for r in got if r['loads']), key=lambda r: sum(max(0, l - 14) for l in r['loads']) / len(r['loads'])); mean = lambda r: sum(r['loads']) / len(r['loads'])
    print(dict(count), 'average load of the middle one', round(sorted(map(mean, good))[len(good) // 2], 1) if good else '', 'of the lightest tenth', round(sorted(map(mean, good))[len(good) // 10], 1) if good else '')
    for r in good[:10]: print(round(mean(r), 1), max(r['loads']), r['name'], r['loads'], 'pistons', r['riders'])
