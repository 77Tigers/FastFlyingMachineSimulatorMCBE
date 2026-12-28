"""Who is heavy in the lightest flyers of a log? heavy.py LOG.. [--top 3]: per graph what each segment gets and gives, with its load."""
import os, sys; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step, classes
argv = sys.argv[1:]; top = 3
if '--top' in argv: i = argv.index('--top'); top = int(argv[i + 1]); del argv[i:i + 2]
best = {}
for f in argv:
    for r in graphs.rows_of(f):
        if r.get('loads') and r.get('text'):
            level = next_step.level(r['loads']); best[r['text']] = min(best.get(r['text'], (99,)), (level, r['loads'], f'{os.path.dirname(f)}/flyers/{r.get("flyer")}'), key=lambda x: x[0])
for text, (level, loads, name) in sorted(best.items(), key=lambda x: x[1][0])[:top]:
    w, a = graphs.parse(text); most = max(loads); print(f'{level:.2f} {len(w)} segments {classes.way(w, a)} {name}')
    for v in range(len(w)): print(f'{v:3} {w[v][::2]} {loads[v]:3}{"*" if loads[v] == most else " "}', 'got', ' '.join(f'{k}{n}<{s}' for (x, k, s), n in sorted(a.items()) if x == v), '| gives', ' '.join(f'{k}{n}>{x}' for (x, k, s), n in sorted(a.items()) if s == v))
