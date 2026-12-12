"""Carrier table: a hopper fired at f (frozen f, f+1, moves otherwise).  Body X can carry it in slot t (both move)
by a glue cell beside it iff the offset (hopper - X) at t never recurs at a slot where X moves and the hopper is frozen
(that glue would drag the frozen hopper).  Prints, per f, which bodies can carry which moving slots."""
import sys
from geo import word, mmwmmw, tower
from power import traj_piston, offsets

def table(bodies, quiet=False):
    ok_f = []
    for f in range(6):
        wp = traj_piston(f)
        cov = {}
        for n, w in bodies.items():
            wx = word(w)
            off = offsets(wp, wx)
            for t in range(6):
                if not (wp[t] and wx[t]): continue
                if any(off[s] == off[t] for s in range(6) if wx[s] and not wp[s]): continue
                cov.setdefault(t, []).append(n)
        need = [t for t in range(6) if wp[t]]
        full = all(t in cov for t in need)
        if full: ok_f.append(f)
        if not quiet: print(f'fire {f}: ' + '  '.join(f'{t}:{"/".join(cov.get(t, [])) or "-"}' for t in need), ' OK' if full else '')
    return ok_f
if __name__ == '__main__':
    B = {'P': mmwmmw(0), 'TA': tower(1), 'TB': tower(4)}
    table(B)
