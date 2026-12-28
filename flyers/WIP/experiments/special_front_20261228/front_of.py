"""The lightest fronts of logs of bricks.py: front_of.py COUNT LOG..: level of the front, and per segment its time, load and movers (`<` pushed by, `>` pulled by). A back segment has load 0; of its pulls only one is made by the front."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
def lag(w):
    p = '101010100000'
    return next((str(t) for t in range(12) if (p + p)[12 - t:24 - t] == w), w.replace('1', 'm').replace('0', '.'))
for log in sys.argv[2:]:
    best = {}
    for r in graphs.rows_of(log):
        if r['loads'] and next_step.level(r['loads']) < best.get(r['graph'], (99,))[0]: best[r['graph']] = next_step.level(r['loads']), r
    print(log, len(best), 'graphs')
    for y, r in sorted(best.values(), key=lambda b: b[0])[:int(sys.argv[1])]:
        words, arrows = graphs.parse(r['text']); print(f"  {y:.2f} {len(words)} segments {r['flyer']}")
        print('    ' + '  '.join(f"{v}@{lag(words[v])}={r['loads'][v]}[" + ' '.join(f"{'<' if k == 'push' else '>'}{s}" + (f'x{n}' if n > 1 else '') for (x, k, s), n in sorted(arrows.items()) if x == v) + ']' for v in range(len(words))))
