"""Is a front carrier cell enclosed?  For word W and cell C (helper slot-0 frame) on relbase_a.pkl, the free cells of a
slime body of word W (each cell + its 2-fold image adds no checker error), and the BFS reach from C.
usage: python encl.py WORD x,y,z"""
import sys, pickle, pathlib
from collections import deque
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb
from slot_closure import PRESETS
w = PRESETS.get(sys.argv[1], sys.argv[1]); c0 = tuple(int(v) for v in sys.argv[2].split(','))
d = pickle.load(open(__import__('os').environ.get('RING', 'relbase_a.pkl'), 'rb')); base = {repr(e) for e in d.check()}
NOIMG = bool(__import__('os').environ.get('NOIMG'))
img = lambda c: (c[0], 5 - c[1], 2 - c[2])
W = tuple(1 if ch == 'm' else 0 for ch in w)
S = d.body('F_S', W, __import__('os').environ.get('MAT', 'S')); H = d.body('F_H', W, 'H')
def ok(c):
    S.cells[c] = ('G',)
    if not NOIMG: H.cells[img(c)] = ('G',)
    e = [x for x in d.check() if repr(x) not in base]
    del S.cells[c]
    if not NOIMG: del H.cells[img(c)]
    return not e
seen = {c0}; q = deque([c0]); n = 0
CAP = int(__import__('os').environ.get('CAP', 40)); XT = int(__import__('os').environ.get('XT', 99)); dist = {c0: 0}
while q and len(seen) < CAP:
    c = q.popleft()
    for y in nb(c):
        if y in seen or not (-3 <= y[0] <= 10): continue
        n += 1
        if ok(y): seen.add(y); q.append(y); dist[y] = dist[c] + 1
        if y[0] >= XT: q.clear(); break
print(sys.argv[1], c0, 'steps to x>=XT', min([v for k2, v in dist.items() if k2[0] >= XT], default=None), 'reach', len(seen), 'max x', max(s[0] for s in seen), sorted(seen)[:12])
