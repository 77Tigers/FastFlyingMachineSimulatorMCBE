from nb import *
delta = tuple(int(v) for v in sys.argv[1].split(','))
o1 = victim_rel(delta, 1); om = victim_rel(delta, -1)
print('X1 origin', o1, 'X-1 origin', om)
def at(o, dx, col): return (o[0] + dx, o[1] + col[0], o[2] + col[1])
# E kit around X1 (victim class 1): in-lane pushers L1(-3), L2(-3), sticky S'(+2), observer at (-1,0) col x+3 facing +y
kitE = {at(o1, -3, (1, 0)): G, at(o1, -3, (0, 1)): G, at(o1, 2, (1, 1)): G, at(o1, 3, (-1, 0)): OBS(2)}
# C kit around X-1 (victim class 2): pushers S'(-1), sticky S(+3)
kitC = {at(om, -1, (1, 1)): G, at(om, 3, (0, 0)): G}
tmpl = dict(CORE); tmpl.update(kitE); tmpl.update(kitC)
d = chain(tmpl, delta, 7, piston_bodies={1, 2, 3, 4, 5})
for e in d.check():
    pass
    print(e)
d.report()
