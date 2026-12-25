"""Why a flyer weighs what it weighs: blocks per segment plus the pistons that it carries, at every one of its moves.

    python tools/riders.py FLYER.. [--exe GRAPH_CONSTRUCT] [--all]

Every piston has to be carried once for each move of the cycle, so the average load is exactly (blocks + pistons) / segments, whatever the graph.
The push limit can not be lower. What lies above it is a matter of balance: segments that are heavy, or that carry more pistons at one move than at
another. One line per flyer; --all: also a line per segment. (Pistons that shove move two segments at once: then the sum is not exact.)"""
import argparse, collections, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('flyers', nargs='+'); p.add_argument('--exe', default=os.path.join(ROOT, 'target', 'release', 'graph-construct')); p.add_argument('--all', action='store_true')
a = p.parse_args()

world = lambda f: subprocess.run([a.exe, 'world', f], capture_output=True, text=True)
for f, got in zip(a.flyers, ThreadPoolExecutor(os.cpu_count() // 2).map(world, a.flyers)):
    if got.returncode: print(f'{f}: {got.stderr.strip()[:150]}'); continue
    d = json.loads(got.stdout); n = len(d['segments']); blocks = collections.Counter(c[0] for c in d['cells']); carried = [collections.Counter() for _ in range(n)]
    seen = collections.Counter()
    for q in d['pistons']:
        # The pistons of one column share a list of roles: each takes the next one.
        key = json.dumps([q['victim'], q['sticky'], q['roles']]); role = q['roles'][seen[key] % len(q['roles'])]; seen[key] += 1
        for t, (_, by) in enumerate(role['carry']):
            for s in by: carried[s][t] += 1
    load = [blocks[s] + max(carried[s].values(), default=0) for s in range(n)]
    print(f"{f}: average {(sum(blocks.values()) + len(d['pistons'])) / n:.2f} = {sum(blocks.values()) / n:.2f} blocks + {len(d['pistons']) / n:.2f} pistons, heaviest {max(load)}")
    if a.all:
        for s in range(n): print(f'  {s:3}: {blocks[s]:3} blocks, carries {" ".join(str(k) for _, k in sorted(carried[s].items()))}, load {load[s]}')
