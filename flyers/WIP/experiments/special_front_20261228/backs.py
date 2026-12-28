"""The lightest whole flyers of logs of few.py or tools/breed.py: backs.py COUNT LOG..: level, seconds of the search until then, per back segment (nobody pushes it) its load, whom it pushes how often and who pulls it, and how much copies of one unit it is."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
for log in sys.argv[2:]:
    best, spent = {}, 0
    for r in graphs.rows_of(log):
        spent += (r.get('seconds') or 0) + (r.get('thinking') or 0)
        if r['loads'] and next_step.level(r['loads']) < best.get(r['graph'], (99,))[0]: best[r['graph']] = next_step.level(r['loads']), round(spent), r
    print(log, len(best), 'graphs,', round(spent), 'thread seconds')
    for y, when, r in sorted(best.values(), key=lambda b: b[:2])[:int(sys.argv[1])]:
        words, arrows = graphs.parse(r['text']); pushed = {v for v, k, _ in arrows if k == 'push'}
        print(f"  {y:.2f} after {when} s, {len(words)} segments, {r.get('flyer')};", *(f"back {v}: load {r['loads'][v]}, pushes {[n for (x, k, s), n in arrows.items() if s == v and k == 'push']}, pulled by {len([1 for a in arrows if a[0] == v])}" for v in range(len(words)) if v not in pushed), sep='  ')
