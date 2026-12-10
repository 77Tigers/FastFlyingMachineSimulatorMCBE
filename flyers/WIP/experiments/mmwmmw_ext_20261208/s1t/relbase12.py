"""12-ring version of relbase.py: ptp/pl19_t12.pkl with one front shed + one relink cell per body (relink_env.py),
the same pattern in every class (M0 own sticky carrier, M1 / M2 S1 sticky pad).  Writes relbase12.pkl."""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
CH = {'X0': ((2, 0, 1), (1, -1, 1)), 'X3': ((2, 5, 5), (1, 5, 4)), 'X6': ((2, 1, 10), (1, 2, 10)), 'X9': ((2, -4, 6), (1, -4, 7)),
      'X1': ((1, 1, 2), (1, 2, 2)), 'X4': ((1, 4, 6), (1, 4, 7)), 'X7': ((1, 0, 9), (1, -1, 9)), 'X10': ((1, -3, 5), (1, -3, 4)),
      'X2': ((1, 3, 3), (1, 4, 3)), 'X5': ((1, 3, 8), (1, 3, 9)), 'X8': ((1, -2, 8), (1, -3, 8)), 'X11': ((1, -2, 3), (1, -2, 2))}
d = pickle.load(open('../ptp/pl19_t12.pkl', 'rb'))
for n, (s, r) in CH.items():
    b = d.bodies[n]; del b.cells[s]; b.cells[r] = ('G',)
e = d.check()
print('errors', len(e))
for x in e: print(' ', x)
L = d.loads()
for n, b in sorted(d.bodies.items(), key=lambda kv: int(kv[0][1:])):
    print(n, len(b.cells), ' '.join(f'{t}:{o + r}' for (bn, t), (o, r, f, rs) in sorted(L.items()) if bn == n))
pickle.dump(d, open('relbase12.pkl', 'wb'))
