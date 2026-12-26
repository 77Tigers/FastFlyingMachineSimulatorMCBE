"""A state machine of a build: two flyers are in the same state if they have the same future, whatever they look like.
    machine.py run EXE OUT.jsonl STEPS SEEDS BRANCHES TEXTFILE    one graph; every seed is stopped after 1, 2, 3 and 5 of 8 rounds, and goes on BRANCHES times with other luck
    machine.py states OUT.jsonl                                   merges flyers whose futures cannot be told apart: the states of every round, and how builds go from one to the next"""
import collections, json, math, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step
ROUNDS = 1, 2, 3, 5


def run(exe, out, steps, seeds, branches, file):
    exe, tmp, text = os.path.abspath(exe), tempfile.mkdtemp(), open(file).read()
    size = text.count('word')

    def one(job):
        seed, at, branch = job
        said = subprocess.run([exe, 'build', '--timing', file, '--steps', str(int(steps) * size // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'AT': str(at), 'BRANCH': str(branch)})
        loads = graphs.loads_in(said.stdout)
        blocks = next((json.loads(x[7:]) for x in said.stderr.splitlines() if x.startswith('BLOCKS')), None)
        with open(out, 'a') as f: f.write(json.dumps(dict(seed=seed, at=at, branch=branch, loads=loads, steps=int(steps), text=text if branch == 1 else None, blocks=blocks if branch == 1 else None)) + '\n')
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(s, a, b) for s in range(1, int(seeds) + 1) for a in ROUNDS for b in range(1, int(branches) + 1)]))


def likely(counts, prior):
    """How likely these ends are if the chances are unknown: log of the Dirichlet-multinomial."""
    n = sum(counts)
    return math.lgamma(sum(prior)) - math.lgamma(n + sum(prior)) + sum(math.lgamma(c + p) - math.lgamma(p) for c, p in zip(counts, prior))


def states(out):
    """{round: [(seeds, counts per end)]}, the ends, and the lightest first."""
    ends = collections.defaultdict(collections.Counter)
    for r in graphs.rows_of(out):
        if r['loads']: ends[r['at'], r['seed']][max(r['loads'])] += 1
    pls = sorted({p for c in ends.values() for p in c})
    prior, found = [2 * sum(c[p] for c in ends.values()) / sum(map(lambda c: c.total(), ends.values())) for p in pls], {}
    for at in ROUNDS:
        groups = [([s], [c[p] for p in pls]) for (a, s), c in ends.items() if a == at]
        while len(groups) > 1:  # merges the two that are likeliest the same, for as long as one state explains both better than two
            pairs = [(likely([x + y for x, y in zip(a[1], b[1])], prior) - likely(a[1], prior) - likely(b[1], prior), i, j) for i, a in enumerate(groups) for j, b in enumerate(groups[:i])]
            best, i, j = max(pairs)
            if best <= 0: break
            a, b = groups.pop(i), groups.pop(j)
            groups.append((a[0] + b[0], [x + y for x, y in zip(a[1], b[1])]))
        found[at] = sorted(groups, key=lambda g: sum(p * n for p, n in zip(pls, g[1])) / sum(g[1]))
    return found, pls


def show(out):
    found, pls = states(out)
    print('ends', pls)
    of = {(at, s): k for at, groups in found.items() for k, g in enumerate(groups) for s in g[0]}
    for at, groups in found.items():
        for k, (seeds, counts) in enumerate(groups): print(f'round {at} state {k}: {len(seeds)} flyers, ends', ' '.join(f'PL{p} {n / sum(counts):.0%}' for p, n in zip(pls, counts)))
    for a, b in zip(ROUNDS, ROUNDS[1:]): print(f'{a} -> {b}:', dict(sorted(collections.Counter((of[a, s], of[b, s]) for (x, s) in of if x == a and (b, s) in of).items())))


if __name__ == '__main__': dict(run=run, states=show)[sys.argv[1]](*sys.argv[2:])
