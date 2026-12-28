"""What kinds of flyers are in logs: kinds.py LOG..: the best level per number of back segments and how each of them gives its pushes, with the size, the loads of the back and the number of builds."""
import os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step
best = {}
for log in sys.argv[1:]:
    for r in graphs.rows_of(log):
        if not r['loads']: continue
        words, arrows = graphs.parse(r['text']); pushed = {v for v, k, _ in arrows if k == 'push'}
        backs = [v for v in range(len(words)) if v not in pushed]
        kind = tuple(sorted('+'.join(map(str, sorted((n for (_, k, s), n in arrows.items() if s == v and k == 'push'), reverse=True))) or '0' for v in backs))
        best.setdefault(kind, []).append((next_step.level(r['loads']), r['size'], [r['loads'][v] for v in backs], r['flyer']))
for kind, all in sorted(best.items(), key=lambda b: min(b[1])[0]):
    y, size, back, file = min(all, key=lambda a: a[0]); print(f'{y:6.2f} {len(kind)} back segments giving {", ".join(kind)}: {size} segments, back loads {back}, {len(all)} builds, {file}')
