"""Single tower test: V (mmwmmw rotation wmmwmm, rests 0,3) + F (mwwmmm, rests 1,2).
F clamps V at slots 1 (rigid pusher CP) and 2 (rigid sticky CS); V pushes itself at 4 (Qa, own RB) and 5 (Qb, own
observer); F moves at 3,4,5,0 by a random-order 4-hopper column around its redstone block."""
import sys, json, pathlib
from route import Router, make_column, Piston, sx
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4]))

WV = (0, 1, 1, 0, 1, 1)
WF = (1, 0, 0, 1, 1, 1)


def skeleton(col_center=(0, -3), qa=(0, 2), qb=(0, 3), vbox=((-4, 4), (-2, 2), (-5, 4)), fbox=((-3, 5), (-2, 2), (-5, 4))):
    cy, cz = col_center
    homes_F = [(2, cy + 1, cz), (2, cy - 1, cz), (2, cy, cz + 1), (2, cy, cz - 1)]   # F-local, slot-0 frame
    # column homes are given at slot s0 = 3 start: abs = local + D_F(3) = +1
    homes = [sx(h, 1) for h in homes_F]
    col = make_column(WF, 'C', 'F', homes)
    P = [Piston('CP', False, 1, (-1, 0, 0), 'V'),
         Piston('CS', True, 1, (3, 0, 0), 'V'),
         Piston('Qa', False, 4, (-1 + 2, qa[0], qa[1]), 'V'),
         Piston('Qb', False, 5, (-1 + 3, qb[0], qb[1]), 'V')]
    bodies = {
        'V': dict(word=WV, mat='S', box=vbox, req=[(0, 0, 0), (0, qa[0], qa[1]), (0, qb[0], qb[1])], rb=True, obs=True),
        'F': dict(word=WF, mat='H', box=fbox, req=[(3, cy, cz), (3, cy + 1, cz), (3, cy - 1, cz), (3, cy, cz + 1), (3, cy, cz - 1)],
                  rb=False, obs=False, fixed_rb=[(2, cy, cz)]),
    }
    return dict(bodies=bodies, pistons=P, columns=[col])


if __name__ == '__main__':
    sk = skeleton()
    r = Router(sk)
    L = r.solve(time=float(sys.argv[1]) if len(sys.argv) > 1 else 60, log=False)
    print('status', r.status, 'L', L)
    if L is not None:
        d = r.design()
        errs = d.check_all()
        print('checker errors', len(errs))
        for e in errs[:20]: print(' ', e)
        d.report()
        out = pathlib.Path(__file__).parent / 'out'; out.mkdir(exist_ok=True)
        f = d.to_flyer(0, limit=L)
        f.save(out / f'tower1_L{L}.flyer')
        print('saved', out / f'tower1_L{L}.flyer')
