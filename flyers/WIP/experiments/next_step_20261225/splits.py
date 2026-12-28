"""Is it hidden in how joints share out their moves? A joint can move its segment with one group of pistons that take turns, or with several groups. splits.py run EXE GRAPH.t OUT.jsonl SEEDS | show OUT.jsonl..    (EXE prints CHOICE after round 3 and at the end)"""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end
from hidden import guess


def run(exe, file, out, seeds):
    exe, text = os.path.abspath(exe), open(file).read()
    def one(seed):
        said = subprocess.run([exe, 'build', '--timing', file, '--steps', str(12000 * text.count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1', 'AT': '3'})
        both, now = [], []
        for x in said.stderr.splitlines():
            if x.startswith('CHOICE'): now.append(dict(victim=int(x.split()[3]), shares=[[int(m[1]), len(m[2].split(',')), int(m[4]), m[3] != ''] for m in re.finditer(r'arrow: (\d+), moves: \{([^}]*)\}, shoves: \{([^}]*)\}.*?pistons: (\d+)', x)]))
            elif x.startswith('BLOCKS'): both.append(dict(loads=json.loads(x[7:])['loads'], choice=now)); now = []
        if len(both) == 2:
            with open(out, 'a') as f: f.write(json.dumps(dict(text=text, seed=seed, flies='(0 problems)' in said.stdout, early=both[0], last=both[1])) + '\n')
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, range(3001, 3001 + int(seeds))))


def show(*paths):
    for path in paths:
        rows = [r for r in t.graphs.rows_of(path) if r['flies']]; y, W = (np.array([end(r[k]['loads']) for r in rows]) for k in ('last', 'early')); c = lambda a, b: np.corrcoef(a, b)[0, 1] if a.std() > 0 and b.std() > 0 else 0.
        def look(r, k):
            """Per arrow with two moves or more: how many groups of pistons it has."""
            return {(g['victim'], a): n for g in r[k]['choice'] for a, n in collections.Counter(s[0] for s in g['shares']).items() if sum(s[1] for s in g['shares'] if s[0] == a) > 1}
        keys = sorted(look(rows[0], 'last')); E, L = (np.array([[look(r, k).get(q, 0) for q in keys] for r in rows], float) for k in ('early', 'last')); rest = y - np.polyval(np.polyfit(W, y, 1), W)
        print(f'{os.path.basename(path)}: {len(rows)} flyers, {len(keys)} joints with more than one move; groups per joint {E.mean():.2f} after round 3, {L.mean():.2f} at the end; the same in {np.mean(E == L):.0%}')
        print(f'   all groups together, with the end weight {c(E.sum(1), y):+.2f}, beside the weight {c(E.sum(1), rest):+.2f}; at the end {c(L.sum(1), y):+.2f} (luck {len(y) ** -.5:.2f}); left out: weight {guess(W[:, None], y):+.2f}, with the groups of every joint {guess(np.c_[W, E], y):+.2f}')
        for k, q in enumerate(keys): print(f'      {q[0]:2d}/{q[1]}: ' + ' '.join(f'{int(n)} groups {np.mean(L[:, k] == n):4.0%} ({y[L[:, k] == n].mean():.2f})' for n in sorted(set(L[:, k]))) + f'  after round 3 with the end {c(E[:, k], y):+.2f}')


if __name__ == '__main__': dict(run=run, show=show)[sys.argv[1]](*sys.argv[2:])
