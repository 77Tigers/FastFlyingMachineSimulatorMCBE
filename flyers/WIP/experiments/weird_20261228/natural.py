"""Graphs in which every piston is where it wants to be: natural.py EXE OUT MINUTES JOBS --speed 4/12 [--backs 0,1] [--steps 12000]
A segment that starts to move 2j ticks later pulls the j-th move of its victim, and in a tiling without any extra glue it is then 1 + 4j / cycle blocks further ahead on the average; the one that pushes all moves is as far
behind as the puller of the last move is ahead. So every segment has a place (when, how far ahead), and a graph is free of strain if every segment has all its helpers at such places.
A finite flyer like that needs at least 6m + 4 segments (`smallest`, a solver): 16, 22, 28, 34 for N2 to N5. The back of it is only pulled, the front only pushed.
--backs K: a pushed segment gets its last K moves from pullers, where there are some."""
import argparse, collections, json, os, random, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
def step(m, j): return j, m + 2 + 2 * j  # half the ticks later, and so much further ahead in 1 / (m + 2) blocks
def go(m, v, by): return (v[0] + by[0]) % (m + 2), v[1] + by[1]
def back(m, v): j, d = step(m, m); return (v[0] - j) % (m + 2), v[1] - d
def smallest(m, long=8, cost=None, seconds=10, seed=1):
    """{place: pushed?} of the smallest one, or of the cheapest: `cost(place, pushed)`."""
    from ortools.sat.python import cp_model
    M = cp_model.CpModel(); all_ = [(a, b) for a in range(m + 2) for b in range(long * (m + 2))]; x = {v: M.NewBoolVar('') for v in all_}; y = {v: M.NewBoolVar('') for v in all_}
    for v in all_:
        M.AddImplication(y[v], x[v]); p = back(m, v)
        if p in x: M.AddImplication(y[v], x[p])
        else: M.Add(y[v] == 0)
        for j in range(1, m + 1): q = go(m, v, step(m, j)); M.AddBoolOr([x[v].Not(), y[v]] + ([x[q]] if q in x else []))
    M.AddBoolOr([x[v] for v in all_ if v[1] < m + 2]); cost = cost or (lambda v, pushed: 100 - pushed)
    M.Minimize(sum(cost(v, 0) * x[v] + (cost(v, 1) - cost(v, 0)) * y[v] for v in all_)); S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = seconds; S.parameters.num_workers = 4; S.parameters.random_seed = seed
    if S.Solve(M) not in (2, 4): return None
    return {v: bool(S.Value(y[v])) for v in sorted(all_, key=lambda v: v[1]) if S.Value(x[v])}
def inner(space, places, backs):
    m, c = space.m, space.cycle; first = '10' * m + '0' * (c - 2 * m); names = {v: i for i, v in enumerate(places)}; words = [space.number[first[-2 * a:] + first[:-2 * a] if a else first] for a, _ in places]; made = {}
    for v, pushed in places.items():
        for j in range(1, m + 1):
            q = go(m, v, step(m, j)); pull = q in names and (not pushed or j > m - backs)
            made[names[v], (2 * v[0] + 2 * j - 2) % c] = ('pull', names[q]) if pull else ('push', names[back(m, v)])
    return tuple(words), made
if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('--speed', default='4/12'); add('--backs', default='0,1'); add('--steps', type=int, default=12000)
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); m, c = map(int, a.speed.split('/')); space = graphs.Space(a.exe, m, c); os.makedirs(a.out + '/flyers', exist_ok=True); places = smallest(m); end = time.time() + 60 * a.minutes
    def one(job):
        b, seed = job; g = space.graph(inner(space, places, b)); e = graphs.estimate(a.exe, g); path = f'{a.out}/flyers/n{m}_{b}_{seed}'; t = time.time()
        try: loads = graphs.build(a.exe, g, a.steps, seed, path, builders=1, seconds=max(1, end - t))
        except Exception as x: return print(b, seed, type(x).__name__, flush=True)
        if loads: open(a.out + '/log.jsonl', 'a').write(json.dumps(dict(name='natural', moves=m, cycle=c, size=len(loads), seed=seed, steps=a.steps, loads=loads, seconds=round(time.time() - t, 2), graph=f'natural {b}', text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n')
        print(f'N{m} backs {b}: {len(g[0])} segments, burden {e["burden"]:.2f}, estimate {max(e["loads"])}, built {loads and (max(loads), round(next_step.level(loads), 2), " ".join(map(str, loads)))} {time.time() - t:.0f} s', flush=True)
    with ThreadPoolExecutor(a.jobs) as pool: list(pool.map(one, [(int(b), s) for b in a.backs.split(',') for s in range(1, 3)]))
