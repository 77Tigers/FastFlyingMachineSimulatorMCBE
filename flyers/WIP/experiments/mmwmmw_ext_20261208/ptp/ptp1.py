"""Push-then-pull re-timing of the PL22 record (rider floor 4: bodies of 17 cells -> PL21).  Same bodies, words,
materials and lane contacts; every run of a body starts with a push (pusher at contact-1, fire r+1 / r+4) and ends with
a sticky pull (sticky at contact+3, fires r+1, pulls r+2 / r+4, r+5).  skeleton(): bodies = contact cells only, no
sources; prints checker errors.  python ptp1.py"""
import sys, time, collections, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptower'))
from pt1 import base, ROOT
from spacetime import Design, sx, nb, DIRS, add


def skeleton(keep_glue=False):
    d0, _ = base([])
    d = Design(); contacts = {}
    for name, B0 in d0.bodies.items():
        B = d.body(name, B0.word, B0.mat)
        if keep_glue: B.cells.update(B0.cells)
        r = next(t for t in range(3) if not B0.word[t])
        for p in d0.pistons:
            if p.victim != name or p.sticky: continue
            c = (p.P[p.f][0] + 1 - B0.D[p.f], p.P[p.f][1], p.P[p.f][2])
            run = 'P' if (p.f - r) % 6 == 2 else 'Q'
            f = (r + 1) % 6 if run == 'P' else (r + 4) % 6
            B.cells[c] = ('G',); contacts[(name, run)] = c
            # positions in the slot-0 frame of the cycle containing f: contact at slot f = c + D[f]
            d.piston(f'{name}{run}a', False, f, (c[0] + B.D[f] - 1, c[1], c[2]), name)
            d.piston(f'{name}{run}b', True, f, (c[0] + B.D[f] + 3, c[1], c[2]), name)
    return d, contacts


if __name__ == '__main__':
    d, con = skeleton()
    print('contacts', con)
    for b, B in d.bodies.items(): print(b, ''.join('m' if x else 'w' for x in B.word), B.mat)
    for p in d.pistons: print(p.name, 'sticky' if p.sticky else 'push', 'f', p.f, 'P', p.P[:6])
    e = d.check(); print(collections.Counter(x[0] for x in e))
    for x in e: 
        if x[0] not in ('no_carrier', 'power'): print(x)
