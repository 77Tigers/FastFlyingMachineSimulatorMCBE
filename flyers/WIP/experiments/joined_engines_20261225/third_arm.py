"""Twins with three arms for two loops, so that each arm makes 2 pushes instead of 3: third_arm.py EXE FLYER ARM STEPS SEEDS OUT
ARM: the segment of FLYER that reaches back for its loop. The new arm C moves like it; the hubs that push the arms push C as well (3 0, 2 1 or 0 3 of the three), the segment that pulls an arm pulls C, in one of the copies.
`plain`: the twins without it, joined by the third push of each arm. Loads of the arms, the hubs and the next ones in the loop are printed apart."""
import collections, itertools, json, os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import grow
exe, flyer, arm, steps, seeds, out = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]; os.makedirs(out, exist_ok=True)
starts, jobs = grow.read(exe, flyer); n = len(starts); word = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12))
base = {(v + n * c, k, s + n * c): m for c in (0, 1) for v in range(n) for (k, s, _), m in jobs[v].items()}
hub = next(s for (v, k, s) in base if v == arm and k == 'push'); puller = next(s for (v, k, s) in base if v == arm and k == 'pull'); after = next(v for (v, k, s), m in base.items() if s == arm and k == 'push' and v < n and m >= 3)
print('hub', hub, 'arm', arm, 'next', after, 'puller', puller, flush=True); C = 2 * n; graphs = {}
def move(g, v, k, s, to, m):
    g = dict(g); g[v, k, s] -= m; g = {a: c for a, c in g.items() if c}; g[v, k, to] = g.get((v, k, to), 0) + m; return g
graphs['plain'] = (move(move(base, after, 'push', arm, arm + n, 1), after + n, 'push', arm + n, arm, 1), 2 * n)
for own, pulled in itertools.product((3, 2), (puller, puller + n)):
    g = move(move(base, after, 'push', arm, C, 1), after + n, 'push', arm + n, C, 1); g[C, 'push', hub] = own; g[C, 'pull', pulled] = 1
    if own < 3: g[C, 'push', hub + n] = 3 - own
    graphs[f'C by hub {own}+{3 - own}, pulled by {"a" if pulled < n else "b"}'] = (g, 2 * n + 1)
g = move(base, after, 'push', arm, C, 1); g[C, 'push', hub] = 3; g[C, 'pull', puller] = 1; graphs['one copy, second arm'] = ({a: m for a, m in g.items() if a[0] < n or a[0] == C}, None)
def build(job):
    name, seed = job; g, N = graphs[name]; used = sorted({x for v, _, s in g for x in (v, s)}); at = {x: i for i, x in enumerate(used)}; path = os.path.join(out, re.sub(r'\W+', '_', name))
    t = f'{path}_{seed}.t'; open(t, 'w').write(''.join(f'word {word(starts[arm] if x == C else starts[x % n])}\n' for x in used) + ''.join(f'arrow {at[v]} {k} {at[s]} {m}\n' for (v, k, s), m in g.items()))
    said = subprocess.run([exe, 'build', '--timing', t, '--steps', str(steps * len(used) // 18), '--seed', str(seed), '-o', f'{path}_{seed}.flyer'], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said); os.remove(t)
    return name, dict(zip(used, map(int, m[1].split(',')))) if m and '(0 problems)' in said else said[-200:]
got = collections.defaultdict(list)
with ThreadPoolExecutor(3) as pool:
    for name, l in pool.map(build, [(name, s) for name in graphs for s in range(1, seeds + 1)]):
        got[name].append(l); L = [x for x in got[name] if isinstance(x, dict)]
        if len(got[name]) < seeds: continue
        if not L: print(name, 'not built', l); continue
        over = [sum(max(0, x - 14) for x in l.values()) for l in L]; mean = lambda of: round(st.mean(l[x] for l in L for x in of if x in l), 1); b = min(L, key=lambda l: (sum(max(0, x - 14) for x in l.values()), sum(l.values())))
        print(f'{name:32} above {st.mean(over):.1f} +- {st.stdev(over) / len(over) ** .5:.1f}, least {min(over)} | arms {mean((arm, arm + n, C))} hubs {mean((hub,))} {mean((hub + n,)) if any(hub + n in l for l in L) else ""} next {mean((after, after + n))} | {sum(b.values())} of {14 * len(b)}: {sorted(b.values(), reverse=True)}', flush=True)
