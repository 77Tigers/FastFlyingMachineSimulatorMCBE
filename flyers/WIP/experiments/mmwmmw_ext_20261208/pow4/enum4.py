"""Enumerate full symmetric picks of pick4.py (all of them, within 4.5 s) and print, per pick, the T0 pieces' glue
cells; with --force S:I fixes sticky S to its option I.   usage: python enum4.py [--force X1Pb:0] [--max N] [--save K OUT.pkl]"""
import sys, copy, time, pickle
sys.argv += ['--noexit']
import importlib.util
spec = importlib.util.spec_from_file_location('p4', 'pick4.py')
src = open('pick4.py').read().split("opts = pickle.load(open('opts4.pkl', 'rb'))")[0]
g = {'__name__': 'p4', '__file__': 'pick4.py'}; exec(src, g)
opts = pickle.load(open('opts4.pkl', 'rb'))
force = {}
if '--force' in sys.argv:
    for kv in sys.argv[sys.argv.index('--force') + 1].split(','):
        s, i = kv.split(':'); force[s] = [opts[s][int(i)]]
MAX = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 50
order = sorted(g['WORD'], key=lambda s: len(force.get(s, opts[s])))
t0 = time.time(); sols = []
def rec(i, d, ch):
    if time.time() - t0 > 4.5 or len(sols) >= MAX: return
    if i == len(order): sols.append((dict(ch), d)); return
    s = order[i]
    for o in force.get(s, opts[s]):
        d2 = copy.deepcopy(d)
        if not g['put'](d2, s, o): continue
        if g['errs'](d2): continue
        ch[s] = o; rec(i + 1, d2, ch); del ch[s]
rec(0, g['d0'], {})
print(len(sols), 'solutions', '%.1fs' % (time.time() - t0))
for k, (ch, d) in enumerate(sols[:MAX]):
    print(k, {s: (o[0] if o[0] == 'R' else 'O', o[1], o[2], o[3]) for s, o in sorted(ch.items()) if s in ('X1Pb', 'X2Pb', 'X0Qb', 'X1Qb')})
pickle.dump(sols, open('enum4.pkl', 'wb'))
if '--save' in sys.argv:
    k = int(sys.argv[sys.argv.index('--save') + 1]); pickle.dump(sols[k][1], open(sys.argv[sys.argv.index('--save') + 2], 'wb'))
    for n, B in sorted(sols[k][1].bodies.items()):
        if n.startswith('F_'): print(n, B.cells)
