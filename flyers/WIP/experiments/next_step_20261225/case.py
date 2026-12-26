"""Case study: a loop of 5 that pushes 3 times (3 bps), one of its moves is a pull by a chain of one segment, and the chain is pushed by one of the loop.
    case.py make GC DIR    writes a timing DIR/c<k>.t for every segment k that can push the chain
    case.py show OUT.jsonl    where is the chain: inside the loop or outside, and what does that do?"""
import subprocess
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *


def make(gc, folder):
    for k in range(5):
        arrows = ['arrow 0 push 1 2', 'arrow 0 pull 5 1', *(f'arrow {i} push {(i + 1) % 5} 3' for i in range(1, 5)), f'arrow 5 push {k} 3']
        got = json.loads(subprocess.run([os.path.abspath(gc), 'estimate'], input='\n'.join(['graph 6 3 10', *arrows]) + '\n', capture_output=True, text=True).stdout)
        print(k, got['pl'], got['loads'], got['timing'].get('words') or got['timing'])
        if 'text' in got['timing']:
            with open(f'{folder}/c{k}.t', 'w') as f: f.write(got['timing']['text'])


def spot(r):
    """Largest step round the axis of the loop (above 1.75 it is stuck), and whether the loop goes round the chain."""
    c, m = collections.defaultdict(list), []
    for v, s, y, z, x in r['last']['pistons']:
        if v < 5 and s < 5: c[s].append((y, z))
        else: m.append((y, z))
    p = np.array([np.mean(c[k], 0) for k in range(5)]); step = lambda q: (lambda a: (np.roll(a, -1) - a + np.pi) % (2 * np.pi) - np.pi)(np.arctan2(q[:, 1], q[:, 0]))
    return np.abs(step(p - p.mean(0))).max(), abs(round(step(p - np.mean(m, 0)).sum() / 2 / np.pi)) > 0


def show(*paths):
    for path in paths:
        rows = [r for r in t.graphs.rows_of(path) if r['flies'] and r['last']]; y = np.array([end(r['loads']) for r in rows]); top = np.array([max(r['loads']) for r in rows]); s = [spot(r) for r in rows]; stuck, a = np.array([x[0] > 1.75 for x in s]), np.array([x[1] for x in s])
        print(os.path.basename(path), len(rows), 'flyers, PL', ' '.join(f'{k}:{n}' for k, n in sorted(collections.Counter(top).items())), f'| ring flat or fallen in: {stuck.mean():.0%}')
        for name, k in (('chain inside', ~stuck & a), ('chain outside', ~stuck & ~a), ('ring broken', stuck)):
            if k.sum(): print(f'     {name:14} {k.sum():4d}, weight in the middle {np.median(y[k]):.2f}, mean {y[k].mean():.2f} +- {y[k].std() / k.sum() ** .5:.2f}, lightest PL{top[k].min()}: {np.mean(top[k] == top.min()):.0%}, heaviest PL{top[k].max()}')


if __name__ == '__main__': dict(make=make, show=show)[sys.argv[1]](*sys.argv[2:])
