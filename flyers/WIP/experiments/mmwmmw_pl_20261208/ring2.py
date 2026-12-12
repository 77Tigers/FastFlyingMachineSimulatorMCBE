"""All-hopper mmwmmw 2-body test: V0 (rests 0,3) and V1 (rests 1,4); each body pushed 4x per cycle by its own
hoppers Pa (first move of run 1, RB), Pb (second move, observer), Qa (first of run 2, RB), Qb (second, observer);
spent hoppers carried by the other body in the owner's rest slots."""
import sys, pathlib
from route import Router, Piston, sx

def word(r): return tuple(0 if t % 3 == r % 3 else 1 for t in range(6))
def D(w): return [sum(w[:t]) for t in range(7)]

def hoppers(name, r, lanes, x0=0):
    """lanes: dict Pa/Pb/Qa/Qb -> (y,z) of the contact cell at body-local x = x0. r = first rest slot."""
    w = word(r); d = D(w)
    fire = dict(Pa=r + 1, Pb=r + 2, Qa=r + 4, Qb=r + 5)
    P = []
    for k, (y, z) in lanes.items():
        f = fire[k] % 6
        P.append(Piston(f'{k}{name}', False, f, (x0 - 1 + d[f], y, z), name))
    return P

def skeleton(sep=3, lanes0=None, lanes1=None, box0=None, box1=None):
    lanes0 = lanes0 or dict(Pb=(-1, 2), Pa=(0, 2), Qa=(2, 2), Qb=(3, 2))
    lanes1 = lanes1 or {k: (y, 2 + sep) for k, (y, z) in lanes0.items()}
    P = hoppers('0', 0, lanes0) + hoppers('1', 1, lanes1)
    bodies = {
        '0': dict(word=word(0), mat='S', box=box0 or ((-4, 2), (-3, 5), (-1, 2 + sep - 1)), req=[(0,) + v for v in lanes0.values()], rb=True, obs=True),
        '1': dict(word=word(1), mat='H', box=box1 or ((-4, 2), (-3, 5), (3, 5 + sep)), req=[(0,) + v for v in lanes1.values()], rb=True, obs=True),
    }
    return dict(bodies=bodies, pistons=P, columns=[])

if __name__ == '__main__':
    sk = skeleton()
    r = Router(sk)
    L = r.solve(time=float(sys.argv[1]), workers=14)
    print('status', r.status, 'L', L, flush=True)
    if L is not None:
        d = r.design()
        errs = d.check()
        print('checker errors', len(errs))
        for e in errs[:20]: print(' ', e)
        d.report()
        for b in d.bodies.values(): print(b.name, sorted(b.cells.items()))
        out = pathlib.Path('out'); out.mkdir(exist_ok=True)
        import pickle; pickle.dump(d, open(out / f'ring2_L{L}.pkl', 'wb'))
        for t0 in range(6): d.to_flyer(t0, limit=L).save(out / f'ring2_L{L}_s{t0}.flyer')
