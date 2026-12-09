"""chain6 with other closures: FOLD 4 -> 12-ring, B = rot90 images (4 segments of A0 A1 A2); FOLD 1 -> 3-ring A0 A1 A2
closing A2 -> A0 directly.  python chain12.py FOLD [N]"""
import sys, json, time, itertools
exec(open('chain6.py').read().split("res = []")[0])
DC = int(__import__('os').environ.get('DC', 1))
def near(a, b): return 1 <= abs(a[0] - b[0]) + abs(a[1] - b[1]) <= DC
T0 = time.time(); fold = int(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 8
res = []
def rot90(c, cy2, cz2):   # quarter turn about (cy2/2, cz2/2), doubled coordinates
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2
    Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
for a0 in pairs_at((0, 1)):
    for K1 in [add2(a0[3], u) for u in U]:
        for a1 in pairs_at(K1):
            if not ok_pair([a0], a1) or not ad(a1[2], a0[3]): continue
            for K2 in [add2(a1[3], u) for u in U]:
                for a2 in pairs_at(K2):
                    if not ok_pair([a0, a1], a2) or not ad(a2[2], a1[3]): continue
                    A = [a0, a1, a2]
                    if fold == 1:
                        if not near(a0[2], a2[3]): continue
                        if any(not ok_pair([A[j] for j in range(3) if j != i], A[i]) for i in range(3)): continue
                        ring = A; res.append((0, A, None)); continue
                    for cy2 in range(-24, 25):
                        for cz2 in range(-24, 25):
                            if (cy2 - cz2) % 2: continue
                            ring = list(A)
                            for s in range(1, 4):
                                ring += [tuple(rot90(c, cy2, cz2) for c in x) for x in ring[-3:]]
                            if not near(ring[3][2], ring[2][3]): continue
                            good = all(ok_pair([ring[j] for j in range(12) if j != i], ring[i]) for i in range(12))
                            if not good: continue
                            for i in range(12):
                                for j in range(i + 1, 12):
                                    if (i - j) % 2: continue
                                    if min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in ring[i][:3] for b in ring[j][:3]) < 3: good = False
                            if not good: continue
                            ys = [c[0] for x in ring for c in x[:3]]; zs = [c[1] for x in ring for c in x[:3]]
                            res.append(((max(ys) - min(ys) + 1) * (max(zs) - min(zs) + 1), A, (cy2, cz2)))
res.sort(key=lambda r: r[0])
print(len(res), '%.1fs' % (time.time() - T0))
for r in res[:N]: print(r)
json.dump([[r[0], r[1], r[2]] for r in res[:200]], open(f'chain{fold}.json', 'w'))
