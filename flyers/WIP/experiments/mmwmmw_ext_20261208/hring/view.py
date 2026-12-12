"""ASCII view of a design at slot t: one grid per z, rows y, cols x.  usage: python view.py IN.pkl [t] [xlo xhi]"""
import sys, pickle
import v1add
d = pickle.load(open(sys.argv[1], 'rb')); t = int(sys.argv[2]) if len(sys.argv) > 2 else 0
xlo, xhi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (-9, 8)
names = list(d.bodies); key = {}
for i, n in enumerate(names): key[n] = ('012345' if n[0] == 'X' else 'abcdefghijklmnopqrstuvw')[int(n[1]) if n[0] == 'X' else i - 6]
occ = {}
for n, b in d.bodies.items():
    for c, k in b.cells.items():
        ch = key[n]
        if k[0] == 'R': ch = '#'
        if k[0] == 'O': ch = '@'
        occ[b.pos(c, t)] = ch
for p in d.instantiate():
    occ[p.P[t]] = 'S' if p.sticky else 'P'
zs = sorted({c[2] for c in occ}); ys = sorted({c[1] for c in occ})
print(' '.join(f'{key[n]}={n}' for n in names))
for z in zs:
    print('z', z)
    for y in ys:
        print('%3d ' % y + ''.join(occ.get((x, y, z), '.') for x in range(xlo, xhi)))
