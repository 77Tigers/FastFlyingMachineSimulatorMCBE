import sys, time
from chain import *
from cls import *
G, R = 'G', 'R'
cells = {(0,1,0):G, (0,0,1):G, (0,0,0):G, (-1,0,0):R, (3,0,0):R, (0,-1,0):G, (1,-1,0):G, (2,-1,0):G, (3,-1,0):G}
pist = [('Pa', False, 1, (-1,1,0)), ('Pb', True, 1, (3,1,0)), ('Qa', False, 4, (1,0,1)), ('Qb', True, 4, (5,0,1))]
delta = tuple(int(v) for v in sys.argv[1].split(','))
d = build(cells, pist, delta, 3, with_pistons={1, 2})
for e in d.check():
    if e[0] != 'no_carrier': print('BASE', e)
t = time.time()
xs = range(-6, 8); ys = range(-3, 3 + 2 * delta[1] + 1); zs = range(-1, 3 + 2 * abs(delta[2]))
res = classify(d, 'X0', xs, ys, zs)
print('t', time.time() - t)
show(res, xs, ys, zs)
