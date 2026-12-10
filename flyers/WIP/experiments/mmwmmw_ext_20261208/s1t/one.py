"""Which duties one helper cell fixes: python one.py PKL WORD MAT x,y,z [WORD MAT x,y,z ...] (cells in the helper's slot-0 frame)"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from slot_closure import PRESETS
d = pickle.load(open(sys.argv[1], 'rb')); base = d.check(); bk = {repr(e) for e in base}
a = sys.argv[2:]
for i in range(0, len(a), 3):
    w = PRESETS.get(a[i], a[i]); n = f'H{i // 3}_{a[i]}{a[i + 1]}'
    if n not in d.bodies: d.body(n, tuple(1 if c == 'm' else 0 for c in w), a[i + 1])
    d.bodies[n].cells[tuple(int(v) for v in a[i + 2].split(','))] = ('G',)
e = d.check()
print('fixed', sorted((x[2], x[1]) for x in base if x not in e))
print('new', [x for x in e if repr(x) not in bk])
print('left', sorted((x[2], x[1]) for x in e if x[0] == 'no_carrier'))
