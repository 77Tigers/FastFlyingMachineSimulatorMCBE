"""Mean load of the lightest graphs by which kinds of words the loops of pushes have (A mmmmww, K mmmwmw, G mmwmmw), all logs."""
import json, glob, collections, numpy as np, hunt, data
from family import loops
import feats as F
T = collections.defaultdict(list)
for r in hunt.read():
    a = r['arrows']; L = loops(r['words'], a)
    for l in r['runs']: T[' + '.join(sorted(''.join(sorted(F.NAMES[r['words'][x]][0] for x in y)) for y in L)) or 'none', r['steps']].append((float(np.mean([l[x] for y in L for x in y] or l)), l, hunt.short(r['words'], a)))
for k, v in sorted(T.items(), key=lambda x: min(x[1])[0]):
    if len(v) > 3: m = min(v); print(k, len(v), 'builds; loop at best', round(m[0], 1), 'median', round(float(np.median([x[0] for x in v])), 1), m[1], m[2][:150])
