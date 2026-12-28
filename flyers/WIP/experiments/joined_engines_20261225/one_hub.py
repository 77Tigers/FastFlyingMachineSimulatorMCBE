"""Twins whose loops are one of six, in which only one hub drives its chain: the front pushes the head of the other chain. one_hub.py EXE FLYER OUT STEPS SEEDS [ONLY..]
Tries every arrow for the joint, every segment of the front that moves at the right ticks as the new driver, for all moves that the hub gave to the head. The two halves are no longer equal."""
import collections, itertools, json, os, re, subprocess, sys
import grow
exe, flyer, out, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); os.makedirs(out, exist_ok=True); log = os.path.join(out, 'log.jsonl')
starts, jobs = grow.read(exe, flyer); n = len(starts); word = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12))
def ring(arrows, N):
    ahead = [{b for (b, k, a), m in arrows.items() if a == i and k == 'push'} for i in range(N)]
    def far(i):
        seen, walk = set(), [i]
        while walk:
            for b in ahead[walk.pop()] - seen: seen.add(b); walk.append(b)
        return seen
    reach = [far(i) for i in range(N)]; return {i for i in range(N) if i in reach[i]}
graphs = {}
for v0 in range(n):
    for a0 in jobs[v0]:
        if a0[0] != 'push': continue
        arrows = {}
        for c, v in itertools.product((0, 1), range(n)):
            for (k, s, _), m in jobs[v].items(): arrows[v + n * c, k, s + n * (c ^ ((v, (k, s, 0)) == (v0, a0)))] = m
        core = ring(arrows, 2 * n)
        if len(core) != 6: continue
        for (d, k, s), m in arrows.items():  # the head of the chain of copy 1: pushed by the loop, not in it
            if k != 'push' or s not in core or d in core or d < n: continue
            for x in range(2 * n):
                if x in core or x == d or (starts[x % n] - starts[d % n]) % 12 != 4: continue
                new = {a: c for a, c in arrows.items() if a != (d, k, s)}; new[d, 'push', x] = new.get((d, 'push', x), 0) + m
                if len(ring(new, 2 * n)) >= 6 and core <= ring(new, 2 * n):
                    gives = sum(c for (_, _, a), c in new.items() if a in core); graphs[f'{a0[1]}>{v0}_{x % n}{"ab"[x // n]}>{d % n}b'] = (new, gives, core)
print(len(graphs), 'graphs', flush=True)
for name, (g, gives, core) in graphs.items():
    if sys.argv[6:] and name not in sys.argv[6:]: continue
    path = os.path.join(out, re.sub(r'\W', '_', name)); L = []
    open(path + '.t', 'w').write(''.join(f'word {word(s)}\n' for s in starts * 2) + ''.join(f'arrow {d} {k} {s} {m}\n' for (d, k, s), m in g.items()))
    for s in range(1, seeds + 1):
        f = f'{path}_{steps}_{s}.flyer'; said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(s), '-o', f], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said)
        if not m or '(0 problems)' not in said: continue
        l = [int(x) for x in m[1].split(',')]; L.append(l); open(log, 'a').write(json.dumps(dict(graph=name, steps=steps, seed=s, loads=l)) + '\n')
    if L: b = min(L, key=grow.price); print(f'{name:16} loop makes {gives / 2} per lap: above', [sum(max(0, x - 14) for x in l) for l in L], 'loop per lap', [sum(l[i] for i in core) / 2 for l in L], 'all', [sum(l) for l in L], '| best: loop', sorted((b[i] for i in core), reverse=True), 'front', sorted((b[i] for i in range(2 * n) if i not in core), reverse=True), flush=True)
