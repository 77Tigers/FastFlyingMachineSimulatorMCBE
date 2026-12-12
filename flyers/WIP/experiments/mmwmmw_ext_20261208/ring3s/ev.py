"""quick layout evaluation: hard errors of the base, then (piston, slot) needs no candidate covers.  argv: spec json file"""
import sys, json, time, os
import r3
from spacetime_route import candidates
t0 = time.time()
spec = dict(r3.SPEC); spec.update(json.load(open(sys.argv[1])))
d = r3.build(spec); e = d.check()
hard = [x for x in e if x[0] != 'no_carrier']
need = {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
print('hard', hard[:6])
box = json.loads(os.environ.get('R3BOX', '[[-6,2],[-4,5],[-4,5]]'))
cov = set()
for b in 'ABC':
    for k, s in candidates(d, b, box).items(): cov |= s
print('uncovered', sorted(need - cov), '%.1fs' % (time.time() - t0))
