"""A changed graph: built anew, or from the blocks of its parent (`graph-construct build --from`)? paired.py OUT.jsonl MOVES/CYCLE CHILDREN JOBS FOLDER..  (folders of breed.py)
Parents: light flyers of these folders; the child is the one breed.py would make. Every way gets the same child and seed, one builder."""
import glob, json, os, random, re, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import breed, graphs, next_step
EXE = os.path.join(ROOT, 'target/release/gc-burden.exe'); out, speed, many, jobs = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); S = graphs.Space(EXE, *map(int, speed.split('/'))); rng = random.Random(5); D = out + '.d'; os.makedirs(D, exist_ok=True)
WAYS = [('new', 12000), ('old', 1500), ('old', 4000), ('old', 12000), ('same', 4000)]
P = []
for d in sys.argv[5:]:
    f = sorted(glob.glob(os.path.join(d, 'flyers', '*.flyer'))); rng.shuffle(f)
    def look(x):
        try: g, l = graphs.look(EXE, x); i = S.inner(g); return (x, g, i, l) if i else None
        except Exception: return None
    with ThreadPoolExecutor(jobs) as p: P += [q for q in p.map(look, f[:60]) if q]
low = min(next_step.level(p[3]) for p in P); P = [p for p in P if next_step.level(p[3]) < low + 1.2]; print(speed, len(P), 'parents from', round(low, 2)); B = breed.Search(S, D, 1)
def build(graph, steps, seed, path, old):
    open(path + '.t', 'w').write(graphs.text(graph)); b = time.time()
    said = subprocess.run([EXE, 'build', '--timing', path + '.t', '--steps', str(steps * len(graph[0]) // 10), '--seed', str(seed), '--builders', '1', '-o', path + '.flyer', *(['--from', old] if old else [])], capture_output=True, text=True).stdout
    return (next_step.level(graphs.loads_in(said)) if '(0 problems)' in said else None), time.time() - b
def go(n):
    f, g, i, l = P[n % len(P)]; k = breed.Known(i, None); k.loads = l; c = B.make('child', k, 12000, random.Random(n)); r = dict(n=n, parent=next_step.level(l), size=len(l), level=[], seconds=[])
    if not c: return
    for w, (how, steps) in enumerate(WAYS): y, s = build(g if how == 'same' else c, steps, n, f'{D}/{n}_{w}', f if how != 'new' else None); r['level'].append(y); r['seconds'].append(s)
    return r
with ThreadPoolExecutor(jobs) as p, open(out, 'w') as o: R = [r for r in p.map(go, range(many)) if r and o.write(json.dumps(r) + '\n')]
for w, (how, steps) in enumerate(WAYS):
    ok = [r for r in R if r['level'][w] is not None]; d = np.array([r['level'][w] - r['parent'] for r in ok]); t = np.mean([r['seconds'][w] for r in R])
    print(f'{speed} {how:4} {steps:6} steps {t:5.1f} s: built {len(ok)}/{len(R)}, above its parent: tenth {np.quantile(d, .1):+.2f} middle {np.median(d):+.2f}; lighter than parent {np.mean(d < -1e-6):.2f}, gained per second {np.maximum(0, -d).sum() / t / len(R):.4f}')
