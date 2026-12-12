"""Cells per body, max model load, checker errors and glue components of a routed ring pickle.  python ringres.py PKL..."""
import pickle, sys
sys.path.insert(0, '.'); import gen2
for pk in sys.argv[1:]:
    d = pickle.load(open(pk, 'rb')); L = d.loads(); cc = gen2.comps(d)
    names = sorted(d.bodies, key=lambda b: int(b[1:]))
    print(pk, 'cells', [len(d.bodies[b].cells) for b in names], 'max load', max(v[0] + v[1] for v in L.values()),
          'errors', len(d.check()), 'comps', max(cc.values()))
