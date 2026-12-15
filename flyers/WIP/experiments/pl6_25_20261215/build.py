"""The PL6 graph at 2.5 bps from tools/graph_search.py, built by hand (2026-12-15).

Segments (graph editor names): A rear; B, C middle; D, E front.  A pushes B and C; B and C pull A; B and C each
push D and E; D pulls B, E pulls C.  Timing in 2 rt slots (4 per cycle, +2 per cycle):
A .m.m   B mm..   C ..mm   D m.m.   E m.m.
  python build.py [out.flyer]     check with tools/spacetime.py and write the flyer
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
from spacetime import Design

def design():
    d = Design(cycle_dx=2, slots=4)
    for name, word, mat in (('A', (0, 1, 0, 1), 'S'), ('B', (1, 1, 0, 0), 'S'), ('C', (0, 0, 1, 1), 'H'),
                            ('D', (1, 0, 1, 0), 'H'), ('E', (1, 0, 1, 0), 'S')):
        d.body(name, word, mat)
    # Cells at the start of slot 0.  Lane B is y=0, lane C y=3 (z=0); D is on the z=-1 side, E on z=+1.
    d.glue('A', (-1, 1, 0), (-2, 1, 0), (-2, 2, 0))       # carries b2 and c2 from the side; a2 and a1 pull these
    d.glue('B', (0, 0, 0), (0, -1, 0)); d.obs('B', (-1, -1, 0), 2)        # observer powers b2
    d.glue('C', (0, 3, 0), (0, 4, 0)); d.obs('C', (-1, 4, 0), 3)          # observer powers c2
    d.glue('D', (2, 0, -1), (2, 1, -1), (2, 2, -1), (1, 2, -1), (1, 3, -1))
    d.rb('D', (0, 2, -1)); d.rb('D', (1, 1, -1)); d.obs('D', (2, -1, -1), 2)  # a1+d1, a2+d2; b1 through (2,0,-1)
    d.glue('E', (2, 0, 1), (2, 1, 1), (2, 2, 1), (1, 2, 1), (1, 3, 1))
    d.rb('E', (0, 2, 1)); d.rb('E', (1, 1, 1)); d.obs('E', (1, 4, 1), 3)      # a1+e1, a2+e2; c1 through (1,3,1)
    # Pistons: position at the start of their fire slot.
    d.piston('b2', False, 1, (0, 0, 0), 'B')      # from A, pushes B
    d.piston('c2', False, 3, (0, 3, 0), 'C')      # from A, pushes C
    d.piston('b1', True, 3, (4, 0, 0), 'B')       # from D, pulls B
    d.piston('c1', True, 1, (2, 3, 0), 'C')       # from E, pulls C
    d.piston('a1', True, 0, (0, 2, 0), 'A')       # on C, pulls A
    d.piston('a2', True, 2, (2, 1, 0), 'A')       # on B, pulls A
    d.piston('d1', False, 0, (0, 3, -1), 'D')     # on C
    d.piston('e1', False, 0, (0, 3, 1), 'E')      # on C
    d.piston('d2', False, 2, (2, 0, -1), 'D')     # on B
    d.piston('e2', False, 2, (2, 0, 1), 'E')      # on B
    return d

if __name__ == '__main__':
    d = design()
    errs = d.check()
    for e in errs: print(*e)
    print(len(errs), 'errors'); d.report()
    if len(sys.argv) > 1: d.to_flyer(0, limit=int(sys.argv[2]) if len(sys.argv) > 2 else 8).save(sys.argv[1])
