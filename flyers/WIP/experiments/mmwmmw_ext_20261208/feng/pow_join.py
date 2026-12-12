"""Power for a joined 4-body W cluster (feng/j_*.pkl): hring/drive.fix_power per piston (RB or observer beside it
at its fire slot on any body, linked by <= PLEN glue cells), one piston per step, <= 4.5 s per run.
usage: python pow_join.py IN.pkl OUT.pkl"""
import sys, pickle, time, collections
sys.argv += ['--plen', '3']
sys.path.insert(0, '../../../../../tools'); sys.path.insert(0, '../hring')
import drive
d = pickle.load(open(sys.argv[1], 'rb')); t0 = time.time()
for e in [e for e in d.check() if e[0] == 'power']:
    if time.time() - t0 > 4.0: break
    d2 = drive.fix_power(d, e[2], t0 + 4.4)
    if d2 is not None: d = d2
    else: print('no power option for', e[2])
e = d.check(); L = d.loads()
print(collections.Counter(x[0] for x in e), {n: len(b.cells) for n, b in d.bodies.items()},
      'maxload', max(o + r for (o, r, f, rs) in L.values()), f'{time.time() - t0:.1f}s')
pickle.dump(d, open(sys.argv[2], 'wb'))
