"""Helper-carried PL19 ring (extension n4_26), rebuilt from the banked ring's design pickle.

Start: ../ptp/pl19_six.pkl, the tools/spacetime.py design of flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer.
1. Every ring body drops two cells (v1.strip): its K ext, which carried its own pushers at u3-u4, and its S1 pusher pad,
   which carried the predecessor's pushers at u2.  The bodies stay connected: 11 cells each.
2. Front bodies of other words (all from the wmwmmm class) carry the pushers there instead.  They are found by
   v1sym.py / fix1.py (1-cell candidates, checker-clean, 2-fold images under (x, 5-y, 2-z)) and listed below.  The
   g2 helpers push their pusher from behind in its own lane.
The ring keeps its S1 sticky pads and S2 pads, so the ring links stay.  Every ring body: 11 cells + <= 4 riders.
Run: python build_v1.py  (writes v1_s3.pkl; then run_v1.py [LIMIT] [--samples] exports and checks the extension)."""
import sys, pickle, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from v1 import strip

HELPERS = [
    ('h_X0Pa', 'wmwmmm', 'S', [(-2, 2, 1), (-2, 3, 1)]),   # X0Pa and X3Pa at u2-u4 (one 2-cell body)
    ('h_X0Qa', 'mmmwmw', 'S', [(-3, -1, 2)]),
    ('h_X3Qa', 'mmmwmw', 'S', [(-3, 6, 0)]),
    ('h_X1Qa', 'wmmmwm', 'S', [(-2, 1, 3)]),
    ('h_X4Qa', 'wmmmwm', 'H', [(-2, 4, -1)]),
    ('h_X2Pa', 'mmwmwm', 'S', [(-2, 6, 3)]),
    ('h_X5Pa', 'mmwmwm', 'S', [(-2, -1, -1)]),
    ('g_X2Qa', 'mmmwmw', 'H', [(-3, 4, 3)]),               # X2Qa at u2
    ('g_X5Qa', 'mmmwmw', 'S', [(-3, 1, -1)]),
    ('g2_X2Qa', 'mwmmmw', 'S', [(-3, 4, 2)]),              # X2Qa at u3, pushed from behind
    ('g2_X5Qa', 'mwmmmw', 'H', [(-3, 1, 0)]),
]

def build():
    d = pickle.load(open(HERE.parent / 'ptp' / 'pl19_six.pkl', 'rb'))
    strip(d)
    for name, w, mat, cells in HELPERS:
        d.body(name, tuple(1 if c == 'm' else 0 for c in w), mat)
        for c in cells: d.glue(name, c)
    return d

if __name__ == '__main__':
    d = build()
    errs = d.check()
    print('errors', errs)
    d.report()
    pickle.dump(d, open(HERE / 'v1_s3.pkl', 'wb'))
