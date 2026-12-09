"""PL22 record re-timed to push-then-pull on its own glue: same contact cells, pusher at contact-1 and sticky at
contact+3 fired at the run's first slot.  Prints the checker errors."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from flyer_to_spacetime import design_from_flyer
from spacetime import Design, sx
REC = str(pathlib.Path(__file__).resolve().parents[4] / 'bank/pl22/pull_twice_mmwmmw.flyer')
def retimed(keep_sources=True):
    d0, info = design_from_flyer(REC, 6)
    d = Design()
    for n, b in d0.bodies.items():
        d.body(n, b.word, b.mat)
        for c, k in b.cells.items():
            if k[0] == 'G' or keep_sources: d.bodies[n].cells[c] = k
    for p in d0.pistons:
        b = d0.bodies[p.victim]; w = b.word; r = next(t for t in range(3) if not w[t])
        if p.sticky: continue
        c0 = sx(p.P[p.f], 1 - b.D[p.f])          # contact, victim slot-0 frame
        run = (p.f - r) % 6                       # 2 (P run) or 5 (Q run)
        f = (r + 1) % 6 if run == 2 else (r + 4) % 6
        cf = sx(c0, b.D[f])
        d.piston(p.name, False, f, sx(cf, -1), p.victim)
        d.piston(p.name + 's', True, f, sx(cf, 3), p.victim)
    return d, d0
if __name__ == '__main__':
    d, d0 = retimed()
    for n, b in d0.bodies.items(): print(n, b.mat, ''.join('m' if x else 'w' for x in b.word), len(b.cells))
    for p in d0.pistons: print(' rec', p.name, p.sticky, p.f, p.P[p.f], p.victim)
    for p in d.pistons: print(' new', p.name, p.sticky, p.f, p.P[p.f], p.victim)
    e = d.check()
    from collections import Counter
    print(len(e), Counter(x[0] for x in e))
    for x in e:
        if x[0] != 'no_carrier': print(' ', x)
