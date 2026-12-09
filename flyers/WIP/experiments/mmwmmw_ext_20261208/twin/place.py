"""Twin placement: O = E 6 ticks later, rot180 about the x-parallel line (y=Ya, z=Za), x-shifted so that B11' rear
face is at x=16 at tick 0 (Unit A timing).  Lists (2Ya, 2Za) with no E-O contact over the snapshot run, and the gap
between B11 and B11'."""
import collections, itertools, time
t0 = time.time()
S = collections.defaultdict(dict)
for l in open('snaps.csv').read().split('\n')[1:]:
    if not l: continue
    t, x, y, z, c = map(int, l.split(',')); S[t][(x, y, z)] = c & 15
H0 = [p for p, c in S[0].items() if 15 <= p[0] <= 17 and 8 <= p[1] <= 9 and 11 <= p[2] <= 16 and c in (2, 6)]
def hostdx(t):
    for dx in range(0, 400):
        if all(S[t].get((p[0] + dx, p[1], p[2])) == S[0][p] for p in H0): return dx
# O at its tick t = E at tick t+6 mirrored; B11 at E tick 6 has dx=3 -> rear 18; want 16: shift -2 (plus E-run drift)
T = [t for t in range(24, 240, 2)]
res = []
for Y2 in range(16, 30):
    for Z2 in range(20, 40):
        ok = True
        for t in T:
            e = S[t]; o = S[t + 6]
            occ = set(e)
            for (x, y, z) in o:
                q = (x - 2, Y2 - y, Z2 - z)
                if q in occ or any((q[0]+a, q[1]+b, q[2]+c) in occ for a, b, c in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))):
                    ok = False; break
            if not ok: break
        if ok:
            # gap between host faces: min manhattan distance between B11 and B11' cells at tick 0
            B = [(p[0], p[1], p[2]) for p in H0]
            Bo = [(p[0] + 1, Y2 - p[1], Z2 - p[2]) for p in H0]  # B11' at tick0: rear 16
            d = min(abs(a[0]-b[0]) + abs(a[1]-b[1]) + abs(a[2]-b[2]) for a in B for b in Bo)
            res.append((d, Y2, Z2))
res.sort(); print(res[:15], 'n', len(res), '%.1fs' % (time.time() - t0))
