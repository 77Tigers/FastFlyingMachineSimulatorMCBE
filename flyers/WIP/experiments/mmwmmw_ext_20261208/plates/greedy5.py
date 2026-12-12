import sys, time, json
from scan5 import *
chosen = [('push', 'HB1', (1, -2, 0), 'T4', ('T4', (0, -1, 0))), ('pull', 'HB2', (1, -1, -1), 'T4', ('T4', (0, -1, 0))),
          ('push', 'QB1', (1, -2, 1), 'Q', ('Q', (0, -1, 0)))]
T = time.time()
for typ, r in [('QB2', ((-1, 6), (-3, 3), (-3, 3)))]:
    res = scan(typ, r, chosen)
    print(typ, len(res), res[:8], round(time.time() - T, 1))
    dist, p, b, e = res[0]
    chosen.append(('push' if typ.endswith('1') else 'pull', typ, p, 'T4' if typ[0] == 'H' else 'Q', (b, e)))
print(chosen)
