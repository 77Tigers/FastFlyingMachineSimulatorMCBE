"""route2 without connectivity: L floor.  python nocon.py LAYOUT T [L_fix]"""
import sys, layouts
from route2 import Router2
spec = getattr(layouts, sys.argv[1])(); spec['off'] = ['connect']
r = Router2(spec)
L = r.solve(time=float(sys.argv[2]), workers=16, L_fix=int(sys.argv[3]) if len(sys.argv) > 3 else None)
print(r.status, L)
if L is not None:
    d = r.design(); print('checker', d.check()[:5]); d.report()
    import pickle; pickle.dump(d, open(f'out/{sys.argv[1]}_nocon_L{L}.pkl', 'wb'))
    for p in d.pistons: print(p.name, p.sticky, p.f, p.pf, p.victim)
