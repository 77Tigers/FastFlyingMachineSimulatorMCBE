"""Pure rings: every segment is pushed by the one behind it and pulled once by the one in front, and the last one pushes the first: ring.py EXE SPEED "LENGTHS" "PULLS" STEPS JOBS [SEEDS]. No root, no front, no end: all segments are alike and have two partners."""
import json, os, sys; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
exe, speed, lengths, pulls, steps, jobs = sys.argv[1:7]; seeds = int(sys.argv[7]) if len(sys.argv) > 7 else 2; m, c = map(int, speed.split('/')); exe = os.path.abspath(exe); O = os.path.join(HERE, 'out/ring'); os.makedirs(O + '/flyers', exist_ok=True)
def one(job):
    n, p, seed = job; word = lambda s: ''.join('1' if (t - s) % c in range(0, 2 * m, 2) else '0' for t in range(c)); g = [word(-4 * i % c) for i in range(n)], {}
    for i in range(n): g[1][i, 'push', (i - 1) % n] = m - p; p and g[1].__setitem__((i, 'pull', (i + 1) % n), p)
    path = f'{O}/flyers/{m}_{n}_{p}_{seed}'; loads = graphs.build(exe, g, int(steps), seed, path, builders=1)
    if loads: open(O + '/log.jsonl', 'a').write(json.dumps(dict(name='ring', moves=m, cycle=c, size=n, seed=seed, steps=int(steps), loads=loads, graph=f'ring {n} {p}', text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n')
    return n, p, loads and round(next_step.level(loads), 2), loads
jobs_ = [(n, p, s) for n in map(int, lengths.split(',')) if 4 * n % c == 0 for p in map(int, pulls.split(',')) for s in range(seeds)]
with ThreadPoolExecutor(int(jobs)) as pool:
    for r in pool.map(one, jobs_): print(*r, flush=True)
