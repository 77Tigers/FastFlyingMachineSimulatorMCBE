"""Are n4_35's power bodies open to the front?  For power body P<k>_0 of pow12.pkl, BFS over cells where one more glue
cell of P<k>_0 (plus its rot90 images on P<k>_1..3) adds no checker error, from the body's glue cell, until x >= XT
(slot-0 frame of the body).  usage: [PKL=pow12.pkl] python open12.py K [XT] [CAP]
K = 3 means power body P3; otherwise a body prefix: F2 (n4_37 carrier, PKL=../s1t/s12both.pkl), MT0S (n4_38, PKL=../s1t/m12c.pkl)."""
import sys, pickle, time
from collections import deque
sys.path.insert(0, '../../../../../tools')
from spacetime import nb
t0 = time.time()
d = pickle.load(open(__import__('os').environ.get('PKL', 'pow12.pkl'), 'rb')); base = {repr(e) for e in d.check()}
k = sys.argv[1]; k = f'P{k}' if k.isdigit() else k; XT = int(sys.argv[2]) if len(sys.argv) > 2 else 9; CAP = int(sys.argv[3]) if len(sys.argv) > 3 else 60
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
B = [d.bodies[f'{k}_{j}'] for j in range(4)]
def ok(c):
    cs = [c]
    for j in range(3): cs.append(rot(cs[-1]))
    if any(cs[j] in B[j].cells for j in range(4)): return False
    for j in range(4): B[j].cells[cs[j]] = ('G',)
    e = [x for x in d.check() if repr(x) not in base]
    for j in range(4): del B[j].cells[cs[j]]
    return not e
c0 = [c for c, v in B[0].cells.items() if v[0] == 'G'][0]
seen = {c0}; q = deque([c0]); dist = {c0: 0}; hit = None
while q and len(seen) < CAP and time.time() - t0 < 4.5:
    c = q.popleft()
    for y in nb(c):
        if y in seen or y in B[0].cells or not (-4 <= y[0] <= 12): continue
        if ok(y):
            seen.add(y); q.append(y); dist[y] = dist[c] + 1
            if y[0] >= XT and hit is None: hit = dist[y]
    if hit is not None: break
print(k, c0, 'steps to x>=%d:' % XT, hit, 'reach', len(seen), 'max x', max(s[0] for s in seen), f'{time.time() - t0:.1f}s')
