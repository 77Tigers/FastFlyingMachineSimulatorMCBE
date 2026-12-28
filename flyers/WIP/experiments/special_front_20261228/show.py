"""Shows the lightest fronts of logs of fronts.py: show.py COUNT LOG..: the front's graph in words. `<` is pushed by, `>` is pulled by; the times are ticks after the root's."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
def lag(w):
    p = '101010100000'
    return next((str(t) for t in range(12) if p[-t:] + p[:-t] == w), w.replace('1', 'm').replace('0', '.'))
for log in sys.argv[2:]:
    best = {}
    for r in graphs.rows_of(log):
        if r['loads']:
            y = next_step.level(r['loads'])
            if r['graph'] not in best or y < best[r['graph']][0]: best[r['graph']] = y, r
    print(log, len(best), 'graphs')
    for y, r in sorted(best.values(), key=lambda b: b[0])[:int(sys.argv[1])]:
        words, arrows = graphs.parse(r['text'])
        print(f"  {y:.2f} ({r['steps'] // 1000}k) ", end='')
        for v in range(len(words)):
            if any(a[0] == v for a in arrows): print(f"{v}@{lag(words[v])}={r['loads'][v]}[" + ' '.join(f"{'<' if k == 'push' else '>'}{s if s < len(words) - 3 else 'out'}x{n}" for (x, k, s), n in sorted(arrows.items()) if x == v) + ']', end='  ')
        print()
