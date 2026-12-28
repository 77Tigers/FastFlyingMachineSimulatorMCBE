"""First the best graphs by the estimate alone (its `burden`), for a long time, and then builds of those: anneal.py EXE OUT --speed 4/12 --minutes 3 --jobs 8 [--copies 1,2,4] [--size 16] [--builds 3] [--steps 12000] [START.t ..]
Every job walks from a random design (or a START): a changed copy is kept if its burden is lower, or by chance if it is a little higher, less and less so. One burden takes about a millisecond."""
import argparse, json, math, os, random, sys, time; from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.dirname(os.path.abspath(__file__))]; import graphs, next_step, copies, roles
FLOOR = {}
def floor(speed, limit, path):
    """Per role the lightest load that was ever built, from all flyers."""
    if not os.path.exists(path): json.dump([[*r, min(c)] for r, c in roles.table(speed, 99).items()], open(path, 'w'))
    FLOOR.update({(a, b): l for a, b, l in json.load(open(path))}); FLOOR['limit'] = limit
def too_heavy(g):
    """Blocks above the limit that the roles of a graph never got rid of. A role that nobody built: as if it were 2 too heavy."""
    return sum(max(0, FLOOR.get(r, FLOOR['limit'] + 2) - FLOOR['limit']) for r in roles.roles({k: int(c) for k, c in g[1].items()}, len(g[0]))) if FLOOR else 0
def walk(job):
    exe, m, c, many, size, seconds, seed, start, out, builds, steps, hot, limit = job; rng = random.Random(seed); copies.Copies.many = (many,); space = (copies.Copies if many > 1 else graphs.Space)(exe, m, c); limit and floor(round(m / c * 10, 2) if m != 4 else 3.33, limit, f'{out}/floor_{m}_{c}.json'); burden = lambda g: (lambda e: (e['burden'] + too_heavy(g), e['loads']) if e else (99, None))(graphs.estimate(exe, g)); now = None; began = time.time()
    while now is None:
        got = space.design(size, rng) if not start else (space.inner(graphs.read(exe, start) if start.endswith('.flyer') else graphs.parse(open(start).read())),)
        if got: now = got[0]
    g = space.graph(now); at, loads = burden(g); best = at, now; count = 0
    while (gone := (time.time() - began) / seconds) < 1:
        heat = hot * (1 - gone) + .01; count += 1; new = space.child(now, rng, loads if rng.random() < .5 else None)
        if new is None: continue
        try: b, l = burden(space.graph(new))
        except Exception: continue
        if b < at or rng.random() < math.exp((at - b) / heat): now, at, loads = new, b, l
        if at < best[0]: best = at, now
    g = space.graph(best[1]); said = []
    for k in range(builds):
        path = f'{out}/flyers/{many}_{seed}_{k}'; t = time.time(); got = graphs.build(exe, g, steps, seed * 100 + k, path, builders=1)
        if got: said.append(got); open(out + '/log.jsonl', 'a').write(json.dumps(dict(name='anneal', moves=m, cycle=c, size=len(got), seed=seed * 100 + k, steps=steps, loads=got, seconds=round(time.time() - t, 2), graph=f'{many}_{seed}', burden=best[0], text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n')
    return best[0], many, seed, len(g[0]), count, sorted(round(next_step.level(l), 2) for l in said)
if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument; add('exe'); add('out'); add('start', nargs='*'); add('--speed', default='4/12'); add('--minutes', type=float, default=1); add('--jobs', type=int, default=8); add('--walks', type=int, default=8); add('--copies', default='1,2,4'); add('--size', default='12,16,24'); add('--builds', type=int, default=3); add('--steps', type=int, default=12000); add('--seed', type=int, default=1); add('--hot', type=float, default=.3); add('--limit', type=int, default=0, help='only graphs in which every segment has a role that was once at this load or below it (roles.py); each block above costs 1')
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); m, c = map(int, a.speed.split('/')); os.makedirs(a.out + '/flyers', exist_ok=True); many = [int(x) for x in a.copies.split(',')]; sizes = [int(x) for x in a.size.split(',')]
    jobs = [(a.exe, m, c, many[i % len(many)], sizes[i // len(many) % len(sizes)], 60 * a.minutes, a.seed * 1000 + i, a.start[i % len(a.start)] if a.start else None, a.out, a.builds, a.steps, a.hot, a.limit) for i in range(a.walks)]
    if a.limit: floor(round(m / c * 10, 2) if m != 4 else 3.33, a.limit, f'{a.out}/floor_{m}_{c}.json')
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(walk, jobs): print('burden {:.2f}, {} copies, walk {}, {} segments, {} tried, built {}'.format(*r), flush=True)
