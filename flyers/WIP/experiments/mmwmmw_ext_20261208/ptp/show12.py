"""Print x-slices (y across, z down) of a chain12 design around some bodies at slot 0 positions.
python show12.py PKL INDEX BODIES   -> letters: body index digit for glue, R redstone block, lanes lowercase p/q"""
import sys, os, json, pickle
from gen2 import build
pk, idx, bs = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(',')
sp, A, (cy2, cz2) = json.load(open(os.environ.get('CHAIN', 'chain4.json')))[idx]
def r90(c):
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
segs = [[tuple(tuple(c) for c in a) for a in A]]
for s in range(3): segs.append([tuple(r90(c) for c in a) for a in segs[-1]])
G = {f'X{3 * s + j}': a for s, seg in enumerate(segs) for j, a in enumerate(seg)}
d = pickle.load(open(pk, 'rb'))
sym = {b: 'abcdefghijkl'[int(b[1:])] for b in bs}
cells = {}
for b in bs:
    for c, k in d.bodies[b].cells.items(): cells[c] = sym[b].upper() if k[0] == 'G' else ('R' if k[0] == 'R' else '?')
lanes = {}
for b in bs:
    P, Q, K, S = G[b]; lanes[tuple(P)] = sym[b] + 'p'; lanes[tuple(Q)] = sym[b] + 'q'; lanes[tuple(K)] = sym[b] + 'k'; lanes[tuple(S)] = sym[b] + 's'
ys = [c[1] for c in cells] + [l[0] for l in lanes]; zs = [c[2] for c in cells] + [l[1] for l in lanes]
xs = sorted({c[0] for c in cells})
print('bodies', {b: sym[b] for b in bs}, 'cells', {b: len(d.bodies[b].cells) for b in bs})
print('lanes', {b: G[b] for b in bs})
for x in xs:
    print('x =', x)
    for z in range(min(zs), max(zs) + 1):
        row = ''
        for y in range(min(ys), max(ys) + 1):
            c = cells.get((x, y, z)); l = lanes.get((y, z))
            row += (c + (l[1] if l else ' ')) if c else (l if l else ' .')
            row += ' '
        print('  ', row)
