"""What the steps of evolve.py do: evolve_look.py OUT..   Per kind of step how far from its start it ends; the family line of the best flyer."""
import collections, os, sys; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools')); import graphs, next_step
for out in sys.argv[1:]:
    R = list(graphs.rows_of(out + '/log.jsonl')); d = collections.defaultdict(list); by = {}; best = None
    for r in R:
        y = next_step.level(r['loads']) if r['loads'] else 99; d[tuple(r['kind'])].append((round(y - r['from_level'], 2), r['seconds']))
        if r['flyer'] and (r['graph'] not in by or y < by[r['graph']][0]): by[r['graph']] = (y, len(r['loads']), r['parent'], r['n'])
    print(out, len(R), 'steps', len(by), 'graphs, sizes', dict(collections.Counter(b[1] for b in by.values() if b[0] < min(b[0] for b in by.values()) + .1)))
    for k in sorted(d): v = [x for x, _ in d[k]]; print(' ', k, len(v), 'better', sum(x < 0 for x in v), 'same', sum(x == 0 for x in v), 'up to .5 worse', sum(0 < x <= .5 for x in v), 'seconds', round(sum(s for _, s in d[k]) / len(v), 1))
    for r in R:
        y = next_step.level(r['loads']) if r['loads'] else 99
        if y < r['from_level'] - 1e-9: print('   better:', r['n'], r['kind'], 'from', r['parent'], round(r['from_level'], 3), '->', round(y, 3), 'segments', len(r['loads']))
