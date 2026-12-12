"""Ring for the S1-pad idea: pl19_six with its six S1 sticky pads removed (each pad carries the predecessor's two
stickies in their u2 slot only).  Ring bodies keep both RBs: 12 cells, worst 5 riders -> 17.
usage: python base.py [--b | --c]   (writes s1base.pkl / s1base_b.pkl, prints errors and loads)"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
PADS = {'X0': (2, 0, 0), 'X1': (1, 1, 2), 'X2': (1, 3, 3), 'X3': (2, 5, 2), 'X4': (1, 4, 0), 'X5': (1, 2, -1)}
PADS_B = dict(PADS, X0=(3, 0, 0), X3=(3, 5, 2))   # variant b: X0 / X3 lose the S2 pad instead (X2Qb / X5Qb at u2 has no outside carrier)
PADS_C = dict(PADS, X0=(-2, 0, 0), X3=(-2, 5, 2))  # variant c: X0 / X3 lose the S1 pusher pad (rear) instead
def ring(pads=None):
    pads = pads or (PADS_C if '--c' in sys.argv else PADS_B if '--b' in sys.argv else PADS)
    d = pickle.load(open(pathlib.Path(__file__).resolve().parent.parent / 'ptp' / 'pl19_six.pkl', 'rb'))
    for n, c in pads.items(): del d.bodies[n].cells[c]
    return d
if __name__ == '__main__':
    d = ring()
    for e in d.check(): print(e)
    L = d.loads()
    for n in sorted(d.bodies):
        print(n, ' '.join(f'{t}:{own + r}' for (bn, t), (own, r, f, rs) in sorted(L.items()) if bn == n))
    pickle.dump(d, open('s1base_c.pkl' if '--c' in sys.argv else 's1base_b.pkl' if '--b' in sys.argv else 's1base.pkl', 'wb'))
