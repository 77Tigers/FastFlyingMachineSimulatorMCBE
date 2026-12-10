"""Per ring body: cells, worst (cells + riders) and the slot, for a spacetime design pkl (ring bodies start with X).
usage: python ringload.py PKL"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
d = pickle.load(open(sys.argv[1], 'rb'))
L = d.loads()
for n, b in sorted(d.bodies.items()):
    rows = [(own + r, t, r) for (bn, t), (own, r, f, rs) in L.items() if bn == n]
    if not rows: continue
    print(n, b.word if isinstance(b.word, str) else ''.join('m' if x else 'w' for x in b.word), 'cells', len(b.cells),
          'per slot', ' '.join(f'{t}:{own_r}' for own_r, t, r in sorted(rows, key=lambda x: x[1])))
