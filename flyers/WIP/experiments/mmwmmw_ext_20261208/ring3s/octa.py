"""Octahedral 6-ring: every plate X_n is carried by X_{n-1}, X_{n+2} (E class) and X_{n+1}, X_{n-2} (C class), so
each body has four carrier partners (all but its rot180 image X_{n+3}).  Chains X0 -> X1 -> X2 from the link tables
(ring links), closure X3 = R(X0), then the second-neighbour links X2 -> X0 ... must be clean table links too (or far
apart).  Ranks by the needs the six independent links cover from the cores (table), checks the best with the full
checker and pad coverage is left to cover.py / ring6route.py.   python octa.py [K] [TOP]   (< 5 s)"""
import sys, json, time, itertools
import ring6
t0 = time.time()
K = int(sys.argv[1]) if len(sys.argv) > 1 else 60
TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 80
T = {}; ALL = {}
for v in range(3):
    for r in range(4):
        ls = json.load(open('links_%d_%d.json' % (v, r)))['links']
        for l in ls: ALL[(v, r, tuple(l['s']))] = l
        ls = sorted(ls, key=lambda l: -(len(l['cv']) + len(l['cw'])))
        T[(v, r)] = ls[:K]
def rel(pa, oa, pb, ob):
    """offset of b seen from a's frame (a's lanes rotated oa): rotate (pb - pa) by -oa; relative rotation ob - oa"""
    d = tuple(x - y for x, y in zip(pb, pa))
    return ring6.rotv(d, -oa), (ob - oa) % 4
def covered(l): return len(l['cv']) + len(l['cw'])
R = ring6.R
cands = []
for r0, r1 in itertools.product(range(4), repeat=2):
    r2 = (2 - r0 - r1) % 4
    for l0 in T[(0, r0)]:
        for l1 in T[(1, r1)]:
            o, p = ring6.build([(l0['s'], r0), (l1['s'], r1)])
            for l2 in T[(2, r2)]:
                s2 = ring6.rotv(l2['s'], o[2])
                end = tuple(a + b for a, b in zip(p[2], s2))
                if end[0] != 0 or end[1] % 2 or end[2] % 2: continue
                sh = (0, -end[1] // 2, -end[2] // 2)
                P = [tuple(a + b for a, b in zip(q, sh)) for q in p]
                P += [R(q) for q in P]; O = o + [(x + 2) % 4 for x in o]
                # second-neighbour links (V = X_{n+2}, W = X_n): X2->X0, X3->X1, X4->X2 (the rest are images)
                tot = covered(l0) + covered(l1) + covered(l2); ok = True
                for a, b in ((2, 0), (3, 1), (4, 2)):
                    s, rr = rel(P[a], O[a], P[b], O[b])
                    l = ALL.get((a % 3, rr, s))
                    far = abs(s[1]) + abs(s[2]) > 8 or abs(s[0]) > 6
                    if l is None and not far: ok = False; break
                    if l is not None: tot += covered(l)
                if ok: cands.append((tot, o, p, sh, (l0['s'], r0), (l1['s'], r1), (l2['s'], r2)))
    if time.time() - t0 > 3.0: print('enum cap'); break
cands.sort(key=lambda c: -c[0])
print(len(cands), 'chains; best coverage', [c[0] for c in cands[:12]], '%.1fs' % (time.time() - t0))
clean = []
for c in cands[:TOP]:
    d = ring6.design(c[1], c[2], c[3]); e = d.check()
    if any(x[0] != 'no_carrier' for x in e): continue
    clean.append({'o': c[1], 'p': c[2], 'shift': c[3], 'links': [c[4], c[5], c[6]], 'score': c[0],
                  'uncovered': sum(x[0] == 'no_carrier' for x in e)})
    if time.time() - t0 > 4.6: break
json.dump(clean, open('octa_clean.json', 'w'))
print(len(clean), 'clean; (score, uncovered)', [(c['score'], c['uncovered']) for c in clean[:10]], '%.1fs' % (time.time() - t0))
