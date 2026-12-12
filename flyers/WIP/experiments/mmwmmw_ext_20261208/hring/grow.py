"""Grow a body backward (-x) from one of its glue cells by up to K cells while the checker stays clean."""
import sys, pickle, copy
from drive import E, glue0
from spacetime import sx
def grow(d, H, K=4):
    base = set(E(d))
    best = None
    for c in sorted(glue0(d.bodies[H])):
        d2 = copy.deepcopy(d); n = 0
        for k in range(1, K + 1):
            c1 = sx(c, -k)
            if c1 in d2.bodies[H].cells: continue
            d3 = copy.deepcopy(d2); d3.glue(H, c1)
            if set(E(d3)) - base: break
            d2 = d3; n = k
        if best is None or n > best[0]: best = (n, d2, c)
    return best
if __name__ == '__main__':
    d = pickle.load(open(sys.argv[1], 'rb'))
    n, d2, c = grow(d, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
    print('grew', n, 'from', c)
    pickle.dump(d2, open(sys.argv[4] if len(sys.argv) > 4 else 'grown.pkl', 'wb'))
