"""The estimate of two builders on graphs from the database: where they pick different timings, are the new ones lighter when built?
usage: python odd.py OLD.exe NEW.exe GRAPHS_PER_SPEED STEPS SEEDS JOBS"""
import sys, os, re, json, random, subprocess, statistics, collections, time
from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = ['tools', 'flyers/data']; from next_step import level; from builds import Builds
old, new, many, steps, seeds, jobs = *map(os.path.abspath, sys.argv[1:3]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
G = collections.defaultdict(dict)
for (words, arrows), loads, how in Builds().rows():
    m, c, n = words[0].count('1'), len(words[0]), len(words)
    if 3 <= n <= 26: G[m, c, min(n // 6, 3)][json.dumps(sorted(arrows.items()))] = (n, arrows)
random.seed(1); L = []
for (m, c, k), d in sorted(G.items()):
    if len(d) < 20: continue
    for key in random.sample(sorted(d), min(many, len(d))):
        n, a = d[key]; L.append((m, c, n, f'graph {n} {m} {c}\n' + ''.join(f'arrow {v} {k} {s} {x}\n' for (v, k, s), x in a.items())))
def said(j):
    x, t = j; s = time.time()
    try: return json.loads(subprocess.run([x, 'estimate'], input=t, capture_output=True, text=True, timeout=120).stdout), time.time() - s
    except Exception: return None, time.time() - s
def build(j):
    x, t, s = j; f = f'target/odd/{abs(hash(t))}_{s}.t'; open(f, 'w', newline='\n').write(t)
    out = subprocess.run([new, 'build', '--timing', f, '--steps', steps, '--seed', str(s), '--builders', '1'], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    r = re.search(r'loads \[([\d, ]+)\]', out); return level([int(v) for v in r[1].split(',')]) if r and '(0 problems)' in out else None
os.makedirs('target/odd', exist_ok=True); D = collections.defaultdict(list)
with ThreadPoolExecutor(jobs) as p:
    e = list(p.map(said, [(x, g[3]) for g in L for x in (old, new)])); pairs = []
    print(len(L), 'graphs, seconds', *[round(sum(v[1] for v in e[i::2]), 1) for i in (0, 1)], 'slowest', *[round(max(v[1] for v in e[i::2]), 1) for i in (0, 1)], flush=True)
    for g, (a, _), (b, _) in zip(L, e[::2], e[1::2]):
        if a and b and 'text' in a['timing'] and a['timing']['text'] != b['timing']['text']: pairs.append((g, a, b))
    print(len(pairs), 'with another timing', flush=True)
    J = [(None, x['timing']['text'], s) for _, a, b in pairs for x in (a, b) for s in range(1, seeds + 1)]
    R = p.map(build, J)
    for g, a, b in pairs:
        v = [[q for q in (next(R) for _ in range(seeds)) if q] for _ in (a, b)]
        if not all(v): print(g[:3], 'failed', *map(len, v)); continue
        d = statistics.mean(v[1]) - statistics.mean(v[0]); D[g[0], g[1]].append((d, min(v[1]) - min(v[0])))
        print(g[:3], 'estimate', a['pl'], b['pl'], f"burden {a['burden']:.2f} {b['burden']:.2f} | built {statistics.mean(v[0]):.2f} {statistics.mean(v[1]):.2f} | best {min(v[0]):.2f} {min(v[1]):.2f}", flush=True)
for k, v in sorted(D.items()): print(k, len(v), *[f'{statistics.mean(x):+.2f}' for x in zip(*v)])
