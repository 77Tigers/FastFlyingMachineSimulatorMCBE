"""table.py LOG WHOLE.txt CHANGES: per change of `whole.py` the levels of its builds, the lightest median first."""
import json, statistics, sys, os, collections
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
names = {graphs.text(graphs.parse(open(f'{sys.argv[3]}/{l.split()[0]}.t').read())): l.strip() for l in open(sys.argv[2])}
found = collections.defaultdict(list)
for r in graphs.rows_of(sys.argv[1]): found[r['text']].append(next_step.level(r['loads']) if r['loads'] else 99)
for i, (t, ys) in enumerate(sorted(found.items(), key=lambda x: (min(x[1]) if len(x[1]) < 3 else statistics.median(x[1])))):
    if i < 14 or 'record' in names[t]: print(i, names[t], ' levels', *(f'{y:.2f}' for y in sorted(ys)))
