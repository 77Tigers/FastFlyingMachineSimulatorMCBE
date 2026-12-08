import sys
from route import Router, cp_model
from tower1 import skeleton
sk = skeleton(); sk['off'] = ['connect']
r = Router(sk)
L = r.solve(time=60, workers=12)
print(r.status, L)
d = r.design()
for b in d.bodies.values():
    print(b.name, sorted(b.cells.items()))
errs = d.check_all(limit=50)
print(len(errs))
for e in errs[:30]: print(e)
