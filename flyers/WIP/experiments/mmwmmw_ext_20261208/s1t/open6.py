"""Are a 2-fold front's bodies open to the front?  For body F<k>_0 of PKL (its image F<k>_1 under (x,y,z) ->
(x,5-y,2-z)), BFS from each of its glue cells over cells where one more glue cell (plus image) adds no checker error,
until x >= XT (body slot-0 frame).  usage: python open6.py PKL K [XT] [CAP]"""
import sys, pickle, time
from collections import deque
sys.path.insert(0, '../../../../../tools')
from spacetime import nb
t0 = time.time()
d = pickle.load(open(sys.argv[1], 'rb')); base = {repr(e) for e in d.check()}
k = sys.argv[2]; XT = int(sys.argv[3]) if len(sys.argv) > 3 else 9; CAP = int(sys.argv[4]) if len(sys.argv) > 4 else 300
img = lambda c: (c[0], 5 - c[1], 2 - c[2])
A, B = d.bodies[f'F{k}_0'], d.bodies[f'F{k}_1']
def ok(c):
    c2 = img(c)
    if c in A.cells or c2 in B.cells or c == c2: return False
    A.cells[c] = ('G',); B.cells[c2] = ('G',)
    e = [x for x in d.check() if repr(x) not in base]
    del A.cells[c]; del B.cells[c2]
    return not e
starts = [c for c, v in A.cells.items() if v[0] == 'G']
seen = set(starts); q = deque(starts); dist = {c: 0 for c in starts}; hit = None
while q and len(seen) < CAP and time.time() - t0 < 4.5 and hit is None:
    c = q.popleft()
    for y in nb(c):
        if y in seen or not (-4 <= y[0] <= 12): continue
        if ok(y):
            seen.add(y); q.append(y); dist[y] = dist[c] + 1
            if y[0] >= XT and hit is None: hit = dist[y]
print(f'F{k}', ''.join('m' if w else 'w' for w in A.word), A.mat, starts, 'steps to x>=%d:' % XT, hit, 'reach', len(seen), f'{time.time() - t0:.1f}s')
