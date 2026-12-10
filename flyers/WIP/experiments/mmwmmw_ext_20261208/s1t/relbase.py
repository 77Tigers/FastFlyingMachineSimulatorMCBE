"""PL19 six-ring with one shed + one relink cell per body (relink.py): 13 cells, worst 5 riders, if helpers carry the
shed duties.  Writes relbase.pkl and lists the open duties (no_carrier).
usage: python relbase.py [CHOICE]   CHOICE a: X0 sheds its own sticky O cell (2,0,1), relinked by (1,0,0)"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
CH = {
    'a': {'X0': ((2, 0, 1), (1, 0, 0)), 'X1': ((1, 1, 2), (1, 2, 2)), 'X2': ((1, 3, 3), (1, 4, 3))},
    'b': {'X0': ((2, 0, 1), (1, 0, 0)), 'X1': ((2, 2, 2), (3, 1, 2)), 'X2': ((2, 4, 3), (3, 3, 3))},
}
k = sys.argv[1] if len(sys.argv) > 1 else 'a'
d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
img = lambda c: (c[0], 5 - c[1], 2 - c[2])
for n, (s, r) in list(CH[k].items()):
    for nn, ss, rr in ((n, s, r), ('X' + str(int(n[1]) + 3), img(s), img(r))):
        b = d.bodies[nn]; del b.cells[ss]; b.cells[rr] = ('G',)
e = d.check()
print('errors', len(e))
for x in e: print(' ', x)
L = d.loads()
for n, b in sorted(d.bodies.items()):
    print(n, len(b.cells), ' '.join(f'{t}:{o + r}' for (bn, t), (o, r, f, rs) in sorted(L.items()) if bn == n))
pickle.dump(d, open(f'relbase_{k}.pkl', 'wb'))
