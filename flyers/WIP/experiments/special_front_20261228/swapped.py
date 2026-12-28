"""swapped.py LOG SWAPS: per flyer the levels of its own graph and of its best swapped ones (swap.py), all built alike by contest.py."""
import collections, glob, os, re, statistics, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
name = {graphs.text(graphs.parse(open(f).read())): os.path.basename(f)[:-2] for f in glob.glob(sys.argv[2] + '/*.t')}; found = collections.defaultdict(list)
for r in graphs.rows_of(sys.argv[1]): found[name[r['text']]].append(next_step.level(r['loads']) if r['loads'] else 99)
for base in sorted({re.sub(r'_\d+$', '', n) for n in found}):
    rows = sorted((statistics.median(ys), min(ys), n) for n, ys in found.items() if re.sub(r'_\d+$', '', n) == base)
    for m, y, n in [r for r in rows if r[2] == base + '_0'] + [r for r in rows if r[2] != base + '_0'][:4]: print(f'{n}: middle {m:.2f}, lightest {y:.2f}, {len(found[n])} builds')
