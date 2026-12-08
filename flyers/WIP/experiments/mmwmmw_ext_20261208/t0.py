import time
from chain import *
G, R = 'G', 'R'
cells = {(0,1,0):G, (0,0,1):G, (0,0,0):G, (-1,0,0):R, (3,0,0):R, (0,-1,0):G, (1,-1,0):G, (2,-1,0):G, (3,-1,0):G}
pist = [('Pa', False, 1, (-1,1,0)), ('Pb', True, 1, (3,1,0)), ('Qa', False, 4, (1,0,1)), ('Qb', True, 4, (5,0,1))]
d = build(cells, pist, (0, 4, 0), 1)
t = time.time(); e = d.check(); print(time.time() - t)
for x in e: print(x)
d.report()
