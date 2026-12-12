"""which kit cells make the template infeasible? connectivity of subsets of the kit (pair conflicts only)."""
from tmodel import *
delta = tuple(int(v) for v in sys.argv[1].split(','))
pad = int(sys.argv[2]) if len(sys.argv) > 2 else 2
o1 = victim_rel(delta, 1); om = victim_rel(delta, -1)
def at(o, dx, col): return (o[0] + dx, o[1] + col[0], o[2] + col[1])
kitE = {at(o1,-3,(1,0)):G, at(o1,-3,(0,1)):G, at(o1,2,(1,1)):G, at(o1,3,(-1,0)):OBS(2)}
kitC = {at(om,-1,(1,1)):G, at(om,3,(0,0)):G}
names = ['E-Pa(-3,L1)', 'E-Qa(-3,L2)', 'E-stk(+2)', 'E-obs', 'C-push(-1)', 'C-stk(+3)']
kits = list(kitE.items()) + list(kitC.items())
for i, (p, v) in enumerate(kits):
    tm = dict(CORE); tm.update({p: v})
    print(names[i], p, v)
    r = solve(tm, delta, box_pad=pad, budget=3, verbose=False, ignore_nc=True)
    print('   ->', 'ok %d cells' % len(r[0]) if r else 'FAIL')
