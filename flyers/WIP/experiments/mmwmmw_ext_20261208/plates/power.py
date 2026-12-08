"""Power table: a piston fired at f moves +1 in every slot except f, f+1.  An RB on body X powers it at a slot start
only when they sit at the right relative offset, so X's RB can serve if the offset (piston - X) at slot f is unique
over the 6 slot starts.  An observer on X pulses at t iff X moved at t-1: it can serve if, among X's pulse slots, the
offset at f is unique (the other pulses then hit other cells)."""
import sys
from geo import word, mmwmmw, tower

def traj_piston(f):
    w = [0 if t % 6 in (f % 6, (f + 1) % 6) else 1 for t in range(6)]
    return w
def offsets(wa, wb):
    """offset (a - b) at each slot start, relative to slot 0."""
    o, out = 0, []
    for t in range(6):
        out.append(o); o += wa[t] - wb[t]
    assert o == 0
    return out
def table(bodies):
    for f in range(6):
        wp = traj_piston(f)
        rb, ob = [], []
        for n, w in bodies.items():
            off = offsets(wp, word(w) if isinstance(w, str) else w)
            if off.count(off[f]) == 1: rb.append(n)
            pulses = [t for t in range(6) if (word(w) if isinstance(w, str) else w)[(t - 1) % 6]]
            if f in pulses and [off[t] for t in pulses].count(off[f]) == 1: ob.append(n)
        print(f'fire {f}: RB on {rb}  observer on {ob}')
if __name__ == '__main__':
    B = {'P': mmwmmw(0), 'TA': tower(1), 'TB': tower(4)}
    for n, w in B.items(): print(n, w)
    table(B)
