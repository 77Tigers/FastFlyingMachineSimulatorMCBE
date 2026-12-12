"""Candidates for the router, filtered to the checkerboard (feng2.lattice_ok).  usage: python fcand.py IN.pkl OUT.pkl x0 x1 y0 y1 z0 z1"""
import sys, pathlib, pickle, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime_route import candidates
from feng2 import lattice_ok
d = pickle.load(open(sys.argv[1], 'rb')); bx = list(map(int, sys.argv[3:9]))
box = ((bx[0], bx[1]), (bx[2], bx[3]), (bx[4], bx[5]))
t = time.time(); cand = {}
for b in d.bodies:
    for k, got in candidates(d, b, box, ignore=('no_carrier', 'power')).items():
        if lattice_ok(k[0], k[1]): cand[k] = got
need = {(e[2], e[1]) for e in d.check() if e[0] == 'no_carrier'}
cov = set().union(*cand.values())
print('candidates', len(cand), 'uncovered', sorted(need - cov), 'time %.1f' % (time.time() - t))
pickle.dump(cand, open(sys.argv[2], 'wb'))
