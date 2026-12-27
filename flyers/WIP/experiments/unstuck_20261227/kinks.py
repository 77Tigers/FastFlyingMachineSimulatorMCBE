"""6: load of a segment against how the joints beside it lie (straight or sideways), for the 8 chains of the builder. MOVES=3|4 kinks.py"""
import crystal, zone; from zone import *
q = {}; steps = {}
for f in START:
    l, sh = crystal.shape(f); v = own(l); st, _ = crystal.joints(sh, len(l))
    for i in range(3, 23): q.setdefault((st[i - 1][:2] != (0, 0)) + (st[i][:2] != (0, 0)), []).append(v[i])
    print(os.path.basename(f), ' '.join(f'{x}' + ('' if i == len(st) or st[i][:2] == (0, 0) else '/') for i, x in enumerate(v)))
for k in sorted(q): print(f'{k} kinks beside it: {len(q[k])} segments,', ', '.join(f'{100 * np.mean(np.array(q[k]) == x):.0f}% at {x}' for x in sorted(set(q[k]))))
