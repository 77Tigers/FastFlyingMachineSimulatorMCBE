"""Occupancy of the PL15 engine around a host body, in the host's frame, per slot (from phase-snapshots CSV)."""
import collections, sys
S = collections.defaultdict(dict)
for l in open(sys.argv[1]).read().split('\n')[1:]:
    if not l: continue
    t, x, y, z, c = map(int, l.split(',')); S[t][(x, y, z)] = c & 15
H0 = {p for p, c in S[0].items() if 15 <= p[0] <= 17 and 8 <= p[1] <= 9 and 11 <= p[2] <= 16 and c in (2, 6)}  # B11 honey+RB
print('host cells', len(H0))
occ = collections.defaultdict(set)
for t in sorted(S):
    if t < 24: continue
    d = S[t]
    # find host offset: dx such that all H0 shifted are in d with the same kinds
    for dx in range(0, 400):
        if all(d.get((p[0] + dx, p[1], p[2])) == S[0][p] for p in H0): break
    else: print('lost', t); continue
    for p, c in d.items():
        q = (p[0] - dx, p[1], p[2])
        if q not in H0: occ[(t // 2) % 6].add(q)
import pickle; pickle.dump((H0, dict(occ)), open('occ_B11.pkl', 'wb'))
allo = set().union(*occ.values())
for x in range(12, 20):
    print('x=', x)
    for y in range(5, 13):
        print('%3d ' % y + ''.join('H' if (x, y, z) in H0 else ('#' if (x, y, z) in allo else '.') for z in range(8, 21)))
