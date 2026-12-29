"""Do light flyers of one graph look alike? alike.py EXE(describe) BUILDS FACTORS GRAPHS: BUILDS flyers per factor (kept in out/made/) and the flyer of the bank. Two flyers are as alike as the part of the neighbouring pistons (at most 4 blocks apart) of one that stand the same way next to each other in the other one,
after the best of the 8 turns and mirrors around the direction of flight. 1: the same flyer; what chance gives is what builds with few steps have."""
import collections, itertools, json, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, count, factors, names = os.path.abspath(sys.argv[1]), int(sys.argv[2]), [float(f) for f in sys.argv[3].split(',')], sys.argv[4].split(',')
def make(job):
    n, f, s = job; path = f'{compare.HERE}/out/made/{n}_{f}_{s}.flyer'
    if not os.path.exists(path):
        words = [l for l in open(compare.timing(n)) if l.startswith('word')]
        subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', str(int(f * 4_000_000 / (40 + sum(w.count('1') for w in words)))), '--seed', str(s), '-o', path], capture_output=True, env=dict(os.environ, SPOT='1000', HEAT='0.05' if f > 1 else '0.1'))
    return path
TURNS = [lambda a, b, s=s, t=t, w=w: (s * b, t * a) if w else (s * a, t * b) for s in (1, -1) for t in (1, -1) for w in (0, 1)]
def read(n, path):
    said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', '15000', '--builders', '1'], capture_output=True, text=True, env=dict(os.environ, HINT=path, HINT_KIND='place', SHOW='5')).stdout.splitlines()
    P = [json.loads(l[2:]) for l in said if l[:2] == 'P ']; S = [json.loads(l[2:])['load'] for l in said if l[:2] == 'S ']
    pairs = [((p['to'], p['from'], p['pull']), (q['to'], q['from'], q['pull']), tuple(b - a for a, b in zip(p['at'], q['at']))) for p, q in itertools.permutations(P, 2) if sum(abs(a - b) for a, b in zip(p['at'], q['at'])) <= 4]
    return next_step.level(S) if S else None, pairs
def alike(a, b):
    best = 0; b = collections.Counter(b)
    for turn in TURNS: best = max(best, sum((collections.Counter((k, l, (*turn(d[0], d[1]), d[2])) for k, l, d in a) & b).values()))
    return 2 * best / (len(a) + sum(b.values()))
if __name__ == '__main__':
    for n in names:
        with ThreadPoolExecutor(2) as pool: paths = {f: list(pool.map(make, [(n, f, s) for s in range(1, count + 1)])) for f in factors}
        with ThreadPoolExecutor(8) as pool:
            bank = read(n, compare.bank(n)); got = {f: [r for r in pool.map(lambda p: read(n, p), v) if r[0]] for f, v in paths.items()}
        for f, v in got.items():
            each = [alike(a[1], b[1]) for a, b in itertools.combinations(v, 2)]; to = [alike(a[1], bank[1]) for a in v]
            print(f"{n} bank {bank[0]:.2f}, {f:g} x the steps: levels {sorted(round(r[0], 2) for r in v)} | alike {st.mean(each):.2f} (most {max(each):.2f}) | with the bank {st.mean(to):.2f} (most {max(to):.2f})", flush=True)
