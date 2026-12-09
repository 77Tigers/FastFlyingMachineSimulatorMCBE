"""Variant V on the PL19 6-ring: each body drops its K ext (own pushers at u3,u4) and its S1 pusher pad (the
predecessor's pushers at u2).  A helper of word rot(wmwmmm) carries each pusher at u2,u3,u4 instead."""
import sys, pickle, pathlib, copy
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from ana import carry_map
from cands import cands, occupied_any, free_for
HERE = pathlib.Path(__file__).resolve().parent

def strip(d):
    cm = carry_map(d)
    gone = []
    for (b, c), L in cm.items():
        pistons = {n for n, u in L}
        us = {u for n, u in L}
        own = all(n.startswith(b) for n in pistons)
        pusher = all(n[-1] == 'a' for n in pistons)          # 'a' = pusher, 'b' = sticky in this pickle
        if pusher and ((own and us == {3, 4}) or (not own and us == {2})):
            gone.append((b, c))
    for b, c in gone: del d.bodies[b].cells[c]
    return gone

def wrot(f):
    """helper word carrying a pusher fired at f at u2, u3, u4 (wmwmmm for f = 1)."""
    base = 'wmwmmm'
    return ''.join(base[(t - (f - 1)) % 6] for t in range(6))

if __name__ == '__main__':
    d = pickle.load(open(HERE.parent / 'ptp' / 'pl19_six.pkl', 'rb'))
    gone = strip(d)
    print('removed', gone)
    errs = d.check()
    from collections import Counter
    print(Counter(e[0] for e in errs))
    for e in errs:
        if e[0] != 'no_carrier': print(e)
    d.report()
    pickle.dump(d, open(HERE / 'v1_strip.pkl', 'wb'))
