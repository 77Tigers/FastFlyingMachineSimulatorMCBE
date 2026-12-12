from tmodel import *
delta = tuple(int(v) for v in sys.argv[1].split(','))
pad = int(sys.argv[2]) if len(sys.argv) > 2 else 2
o1 = victim_rel(delta, 1); om = victim_rel(delta, -1)
def at(o, dx, col): return (o[0] + dx, o[1] + col[0], o[2] + col[1])
kitE = {at(o1,-3,(1,0)):G, at(o1,-3,(0,1)):G, at(o1,2,(1,1)):G, at(o1,3,(-1,0)):OBS(2)}
kitC = {at(om,-1,(1,1)):G, at(om,3,(0,0)):G}
tmpl = dict(CORE); tmpl.update(kitE); tmpl.update(kitC)
r = solve(tmpl, delta, box_pad=pad)
if r:
    sol, d = r
    print(sorted(sol.items())); d.report()
