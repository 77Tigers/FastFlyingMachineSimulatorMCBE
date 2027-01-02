"""The graphs of the records built the same way as trees.py does: base.py SEEDS. Levels at 12,000 and 96,000 steps, and the burden."""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
os.makedirs('out/base.d', exist_ok=True)
for f in ('pl10/nineteen_segments_3bps', 'pl10/twenty_one_segments_3bps', 'pl14/twenty_one_segments_333', 'pl14/twenty_four_segments_333'):
    g, l = graphs.look(forward.EXE, f'../../../bank/{f}.flyer'); out = []
    for steps in (12000, 96000):
        with ThreadPoolExecutor(8) as p: out.append(sorted(round(next_step.level(x), 2) for x in p.map(lambda s: graphs.build(forward.EXE, g, steps, s, f'out/base.d/{s}', 1), range(1, int(sys.argv[1]) + 1)) if x))
    print(f, 'burden', graphs.estimate(forward.EXE, g)['burden'], '12,000:', out[0], '96,000:', out[1], flush=True)
