import pickle, copy, time, sys
import drive as D
d = pickle.load(open(sys.argv[1], 'rb')); H = sys.argv[2]; t = int(sys.argv[3])
base = D.E(d)
from collections import Counter
c = Counter()
for opt in dict(D.piston_opts(d, H))[t]:
    sticky, f, pos, extra = opt
    d2 = copy.deepcopy(d)
    for x in extra or (): d2.glue(H, x)
    e1 = set(D.E(d2)) - set(base)
    if e1: c['extra cell errors'] += 1; continue
    d2.piston('Z', sticky, f, pos, H); e = D.E(d2)
    st = [x for k, x in e.items() if k not in base and not (x[0] in ('no_carrier', 'power') and x[2] == 'Z')]
    if st: c['piston: ' + st[0][0]] += 1; continue
    d3 = D.fix_carriers(d2, 'Z', time.time() + 1)
    if d3 is None:
        miss = [x[1] for x in e.values() if x[0] == 'no_carrier' and x[2] == 'Z']
        c[f'carriers fail (slots {sorted(miss)})'] += 1; continue
    d4 = D.fix_power(d3, 'Z', time.time() + 1)
    c['power fail' if d4 is None else 'OK load %d' % D.maxload(d4)] += 1
for k, v in c.most_common(): print(v, k)
