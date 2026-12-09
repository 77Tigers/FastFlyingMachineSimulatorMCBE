"""Contact-x offsets for a gen2 geometry with a checker-clean skeleton (only carrier gaps).  python xscan.py GEOM"""
import sys, time, itertools, collections
from gen2 import *
T0 = time.time(); g = GEOMS[sys.argv[1]]; ok = []
for xs in itertools.product(range(-5, 6), repeat=len(g) - 1):
    geo = [g[0]] + [b[:5] + (x,) + b[6:] for b, x in zip(g[1:], xs)]
    e = build(geo).check()
    h = collections.Counter(x[0] for x in e if x[0] != 'no_carrier')
    if not h: ok.append((sum(map(abs, xs)), xs))
    if time.time() - T0 > 4.5: print('time cap'); break
ok.sort(); print(len(ok), ok[:20], '%.1fs' % (time.time() - T0))
