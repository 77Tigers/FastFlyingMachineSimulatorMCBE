"""relbase12.pkl with every ring body's front redstone block (R cell at x == 3) removed -> relbase12_norb.pkl.
Combines both ways to reach 18 on the rot90 12-ring: pad shed + relink (relbase12) and RB drop (n4_35)."""
import sys, pickle
sys.path.insert(0, '../../../../../tools')
import spacetime  # noqa: F401  (pickle classes)
d = pickle.load(open('relbase12.pkl', 'rb'))
n = 0
for b in d.bodies.values():
    for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]:
        del b.cells[c]; n += 1
print('removed', n)
pickle.dump(d, open('relbase12_norb.pkl', 'wb'))
L = d.loads(); print('max ring load', max(o + r for (o, r, f, rs) in L.values()))
