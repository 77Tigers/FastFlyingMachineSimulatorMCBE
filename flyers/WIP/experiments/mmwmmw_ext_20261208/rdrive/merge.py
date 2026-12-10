"""Ring-driven front, step 1: n4_28's helpers (../hring/fs2.pkl: ring cut to x <= 1, 14 front helper bodies in 30
pieces) merged by word and material into one body each (H_<word><S|H>, 12 bodies), pieces not yet connected.
usage: python merge.py   -> m0.pkl"""
import sys, pickle, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools')); sys.path.insert(0, str(HERE.parent / 'hring'))
import spacetime, v1add
from spacetime import Design
src = pickle.load(open(HERE.parent / 'hring' / 'fs2.pkl', 'rb'))
d = Design(src.dx); d.pistons = src.pistons; d.columns = src.columns
for n, b in src.bodies.items():
    w = ''.join('m' if x else 'w' for x in b.word)
    m = n if n.startswith('X') else f'H_{w}{b.mat}'
    if m not in d.bodies: d.body(m, b.word, b.mat)
    for c, v in b.cells.items():
        assert c not in d.bodies[m].cells; d.bodies[m].cells[c] = v
e = d.check(); print('errors', len(e), e[:4])
import collections
for n, b in sorted(d.bodies.items()):
    if n.startswith('H_'): print(n, len(b.cells))
pickle.dump(d, open(HERE / 'm0.pkl', 'wb'))
