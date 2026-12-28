"""6: the same chain with and without a slope or shifts: differences per chain. paired.py"""
import json, os; from lab import *
for name, b, best in (('tilt', 5, 8), ('tilt4', 6, 10)):
    v = {}
    for x in rows(name):
        w, slope, heat, s, k, steps, shift = x['key']
        if heat == '0.03': v.setdefault((steps, w, shift), {}).setdefault(s, []).append(sum(max(0, l - 20 - best) for l in x['end'][b:][3:-1]))
    v = {k: {s: np.mean(q) for s, q in d.items()} for k, d in v.items()}; f = lambda a, c: '{:+.1f} +- {:.1f}'.format(*err([v[a][s] - v[c][s] for s in v[a] if s in v[c]])) if a in v and c in v else '-'
    for steps in sorted({k[0] for k in v}):
        print(name, steps, '| front against flat: usual', f((steps, 'front', False), (steps, 'flat', False)), 'with shifts', f((steps, 'front', True), (steps, 'flat', True)), '| back against flat:', f((steps, 'back', False), (steps, 'flat', False)), f((steps, 'back', True), (steps, 'flat', True)), '| shifts against usual: flat', f((steps, 'flat', True), (steps, 'flat', False)), 'front', f((steps, 'front', True), (steps, 'front', False)))
