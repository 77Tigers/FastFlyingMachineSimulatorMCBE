"""sheet1d.py with two x levels per body: the contact sheet s_k and one extra level s_k + e_k (all of a body's carrier
cells sit at one of the two).  Screw symmetry fixes bodies 3..5 from 0..2.  Feasibility first, then the best max
riders (each piston uses every valid touch: an upper bound).  Each run covers a slice of s_1 values (<= 5 s).
usage: python sheet2.py RANGE S1   -> prints feasible (template, s, e, riders)"""
import itertools, sys, time
exec(open('sheet1d.py').read().split("def evaluate")[0])
R = int(sys.argv[1]); S1 = int(sys.argv[2])
t0 = time.time(); found = []
for name, tmpl in TEMPL.items():
    for s2 in range(-R, R + 1):
        s = [0, S1, s2, 0, 0, 0]
        for k in range(3): s[k + 3] = s[k] + 2 - D[k + 3][3]
        pist = []
        for j in range(6):
            for t, kind in tmpl:
                f = (t - j) % 6 if kind == 'push' else (t - 1 - j) % 6
                xf = s[j] + D[j][f] + (-1 if kind == 'push' else 3)
                xs, mv = ptrack(f, xf); need = sum(1 << u for u in range(6) if mv[u])
                tab = {}
                for k in range(6):
                    for a in range(-12, 13):
                        meet = [u for u in range(6) if a + D[k][u] == xs[u]]
                        if not meet or (f in meet and WD[k][f] and not (kind == 'push' and k == j)): continue
                        m = sum(1 << u for u in meet if WD[k][u] and mv[u])
                        if m: tab[(k, a)] = m
                pist.append((need, tab))
        for e in itertools.product(range(-R, R + 1), repeat=3):
            if 0 in e: continue
            lev = [{s[k], s[k] + e[k]} for k in range(3)]
            lev += [{a + 2 - D[k + 3][3] for a in lev[k]} for k in range(3)]
            ok = True
            for need, tab in pist:
                m = 0
                for k in range(6):
                    for a in lev[k]: m |= tab.get((k, a), 0)
                if m & need != need: ok = False; break
            if ok:
                rid = [[0] * 6 for _ in range(6)]
                for need, tab in pist:
                    for k in range(6):
                        for a in lev[k]:
                            for u in range(6):
                                if tab.get((k, a), 0) >> u & 1: rid[k][u] += 1
                found.append((max(map(max, rid)), name, tuple(s), e))
    if time.time() - t0 > 4.6: print('timeout at', name); break
found.sort()
print('S1', S1, 'feasible', len(found), found[:5], '%.1fs' % (time.time() - t0))
