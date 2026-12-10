"""T0 body try: ../s1t/t0k.pkl (both Pb carriers in MT0S_j, power removed) + one X1Pb and one X2Pb power option
(S images, given by power cell and glue cell) with rot90 images.  usage: python t0try.py Q1 G1 Q2 G2 OUT.pkl, then
PKL=OUT.pkl python merge12.py OUT2.pkl --merge none --words T0S --rootsmall --loosep  (NOTES 11:05)"""
import sys, pickle
sys.path.insert(0, '../../../../../tools'); import spacetime
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])
fl = {'S': 'H', 'H': 'S'}
d = pickle.load(open('../s1t/t0k.pkl', 'rb')); o = pickle.load(open('powopts12.pkl', 'rb'))
want = {'X1Pb': (eval(sys.argv[1]), eval(sys.argv[2])), 'X2Pb': (eval(sys.argv[3]), eval(sys.argv[4]))}
B = [d.bodies[f'MT0S_{j}'] for j in range(4)]
for s, (Q, G) in want.items():
    hit = None
    for _, w, k, m, q, g, v in o[s]:
        for i in range(4):
            if m == 'S' and q == Q and g == G: hit = (k, v); break
            q, g, v, m = rot(q), rot(g), rotv(v), fl[m]
        if hit: break
    k, v = hit; qq, gg, vv = Q, G, v
    for j in range(4):
        B[j].cells[qq] = ('R',) if k == 'R' else ('O', NB.index(tuple(-x for x in vv)))
        B[j].cells[gg] = ('G',)
        qq, gg, vv = rot(qq), rot(gg), rotv(vv)
e = d.check(); print('errors', len(e), e[:2]); pickle.dump(d, open(sys.argv[5], 'wb'))
