"""How good is the estimate of the graph constructor, and what are the numbers in `Estimate::expected` (src/construct/estimate.rs)?

    python tools/estimate_fit.py build GRAPHS.json OUT.jsonl [SEED]     estimates every graph (a list of texts for `graph-construct estimate`) and builds its timing once
    python tools/estimate_fit.py fit OUT.jsonl...                       fits the expected PL, tested on cycles that it did not see

GC=path takes another graph-construct. The builds behind the numbers are in flyers/WIP/experiments/estimate_20261225."""
import collections, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GC = os.environ.get('GC', os.path.join(ROOT, 'target', 'release', 'graph-construct'))


def build(graph, seed):
    """The estimate of a graph and the PL of a flyer with that timing: None if there is no timing or it cannot be built."""
    got = json.loads(subprocess.run([GC, 'estimate'], input=graph, capture_output=True, check=True, text=True).stdout)
    pl = None
    if 'text' in got['timing']:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'timing.txt')
            with open(path, 'w') as file: file.write(got['timing']['text'])
            out = subprocess.run([GC, 'build', '--timing', path, '--seed', seed, '-o', os.path.join(folder, 'out.flyer')], capture_output=True, text=True).stdout
        found = re.search(r'PL (\d+), .*flies \(0 problems\)', out)
        pl = found and int(found[1])
    return dict(graph=graph, pl=pl, est=got['pl'], loads=got['loads'], extra=got['extra'])


def ranks(values):
    order = sorted(values)
    return np.array([(order.index(v) + len(order) - 1 - order[::-1].index(v)) / 2 for v in values])


def fit(paths):
    rows = [row for path in paths for row in map(json.loads, open(path)) if row['pl']]
    groups = collections.defaultdict(list)
    for row in rows: groups[' moves in '.join(row['graph'].split('\n')[0].split()[2:4])].append(row)
    def heaviest(r):
        """The heaviest two that are partners, half of what they weigh together."""
        arrows = [line.split() for line in r['graph'].split('\n') if line.startswith('arrow')]
        return max(r['loads'][int(a[1])] + r['loads'][int(a[3])] for a in arrows) / 2
    known = lambda rows: np.array([[heaviest(r), 1] for r in rows], float)
    built = lambda rows: np.array([r['pl'] for r in rows], float)
    solve = lambda rows: np.linalg.lstsq(known(rows), built(rows), rcond=None)[0]
    for name, own in sorted(groups.items()):
        if len(own) < 30: continue
        y, others = built(own), solve([r for r in rows if r not in own])
        for what, p in (('the estimate', np.array([r['est'] for r in own], float)), ('expected', known(own) @ others)):
            top = y[np.argsort(p, kind='stable')[:20]]
            print(f'{name}, {len(own)} graphs, {what:12}: built - {what} {np.mean(y - p):+.2f}, rms {np.sqrt(np.mean((y - p) ** 2)):.2f}, rank correlation {np.corrcoef(ranks(list(p)), ranks(list(y)))[0, 1]:.2f}, '
                  f'best of its top 20: PL{top.min():.0f} (of all: PL{y.min():.0f})')
    print('heaviest pair, constant:', np.round(solve(rows), 2))


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == 'fit': fit(sys.argv[2:])
    else:
        graphs, seed = json.load(open(sys.argv[2])), (sys.argv[4:] or ['1'])[0]
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) * 2 // 3)) as pool, open(sys.argv[3], 'w') as out:
            for row in pool.map(lambda graph: build(graph, seed), graphs):
                out.write(json.dumps(row) + '\n')
