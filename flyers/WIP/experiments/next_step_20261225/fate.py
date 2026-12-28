"""Is the end of a build settled by the flyer that it has after some rounds, and by what in it?
    fate.py run EXE OUT.jsonl AT STEPS SEEDS BRANCHES LEAST MOST GRAPHS     builds: the same up to round AT, from there with other luck per branch (EXE knows AT and BRANCH, and prints FEATURES then)
    fate.py learn OUT.jsonl ..                                              how much of the end is settled, and which features say more than the weight does"""
import json, math, os, random, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step


def run(exe, out, at, steps, seeds, branches, lo, hi, count):
    steps, seeds, branches, lo, hi, count = map(int, (steps, seeds, branches, lo, hi, count))
    found, exe, tmp = {}, os.path.abspath(exe), tempfile.mkdtemp()
    for d in ('score_333', 'score_357_guess', 'score_357', 'N3_from_nothing', 'fam57c', 'bred6'):
        for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
            if r['loads'] and lo <= len(r['loads']) <= hi: found.setdefault(r['text'], r)
    found = list(found.values()); random.Random(3).shuffle(found)
    pick = [[r for r in found if r['moves'] == m][k] for k in range(count) for m in sorted({r['moves'] for r in found})]

    def one(job):
        i, seed, branch = job
        path = f'{tmp}/{i}_{seed}_{branch}.t'
        with open(path, 'w') as f: f.write(pick[i]['text'])
        said = subprocess.run([exe, 'build', '--timing', path, '--steps', str(steps * len(pick[i]['loads']) // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'AT': at, 'BRANCH': str(branch)})
        line = [x for x in said.stderr.splitlines() if x.startswith('FEATURES')]
        loads = graphs.loads_in(said.stdout)
        if line and loads:
            row = dict(at=int(at), steps=steps, moves=pick[i]['moves'], cycle=pick[i]['cycle'], text=pick[i]['text'], seed=seed, branch=branch, loads=loads, features={k: float(v) for k, v in (x.split('=') for x in line[0].split()[1:])})
            with open(out, 'a') as f: f.write(json.dumps(row) + '\n')
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(i, s, b) for s in range(1, seeds + 1) for i in range(len(pick)) for b in range(1, branches + 1)]))


def learn(*logs):
    groups = {}
    for log in logs:
        for r in graphs.rows_of(log): groups.setdefault((r['text'], r['steps'], r['at']), {}).setdefault(r['seed'], []).append(r)
    X, Y, G, within, between = [], [], [], [], []
    names = None
    for g, seeds in enumerate(groups.values()):
        ends = {s: [weight(r['loads']) for r in rows] for s, rows in seeds.items()}
        full = [np.array(e) for e in ends.values() if len(e) > 1]
        w = np.mean([e.var(ddof=1) for e in full]); m = len(full[0])
        b = np.var([e.mean() for e in full], ddof=1) - w / m
        within.append(w); between.append(b)
        names = list(next(iter(seeds.values()))[0]['features'])
        F = np.array([[rows[0]['features'][n] for n in names] for rows in seeds.values()]); y = np.array([np.mean(e) for e in ends.values()])
        X.append((F - F.mean(0))); Y.append(y - y.mean()); G += [g] * len(y)
    X, Y, G = np.concatenate(X), np.concatenate(Y), np.array(G)
    scale = X.std(0); keep = scale > 1e-9; X, names = X[:, keep] / scale[keep], [n for n, k in zip(names, keep) if k]
    w, b = np.mean(within), np.mean(between)
    print(f'{len(groups)} graphs, {len(Y)} flyers: spread of the end of one flyer with other luck {math.sqrt(w):.2f}, between flyers {math.sqrt(max(0, b)):.2f}: {b / (b + w):.0%} is settled')
    noise = w / np.mean([len(r) for s in groups.values() for r in s.values()])  # of the mean of the branches
    one = names.index('weight'); slope = X[:, one] @ Y / (X[:, one] @ X[:, one]); rest = Y - slope * X[:, one]
    settled = max(1e-9, Y.var() - noise)
    print(f'of what is settled the weight explains {1 - (rest.var() - noise) / settled:.0%}')
    for k in np.argsort([-abs(np.corrcoef(X[:, k], rest)[0, 1]) if k != one else 0 for k in range(len(names))]):
        if k == one: continue
        A = X[:, [one, k]]; c, *_ = np.linalg.lstsq(A, Y, rcond=None); r = Y - A @ c; se = math.sqrt(r.var() * np.linalg.inv(A.T @ A)[1, 1])
        per = [np.linalg.lstsq(A[G == g], Y[G == g], rcond=None)[0][1] for g in range(len(groups))]
        print(f'  {names[k]:10} {c[1]:+.3f} per spread, {c[1] / se:+.1f} se; the same sign in {max(sum(p > 0 for p in per), sum(p < 0 for p in per))} of {len(per)} graphs')
    # All together, on graphs that they were not learned from.
    for some, what in ((slice(one, one + 1), 'weight alone'), (slice(None), 'all features')):
        said = np.zeros(len(Y))
        for g in set(G):
            A = X[G != g][:, some]; said[G == g] = X[G == g][:, some] @ np.linalg.solve(A.T @ A + 20 * np.eye(A.shape[1]), A.T @ Y[G != g])
        print(f'{what}, on other graphs: goes with the end {np.corrcoef(said, Y)[0, 1]:.2f}, of at most {math.sqrt(settled / Y.var()):.2f}')


def weight(loads):
    """As `weight` in price.rs: only to have something finer than the level here, it decides nothing."""
    return math.log(sum(1.6 ** x for x in loads), 1.6)


if __name__ == '__main__': dict(run=run, learn=learn)[sys.argv[1]](*sys.argv[2:])
