"""Ring geometry for r12.py / rip12m.py.  Default: CHAIN json (chainL style), 4 rot90 segments of 3 -> 12-ring.
env RINGJ=tightR_6.json: a tight 6-ring (tightR.py list of (P, Q, K, S)); bodies 3..5 are rebuilt as the rot180 images
of 0..2 about K0 + K3 (every tight 6-ring found is centrally symmetric).  Returns (segs, rot, NB): rot maps segment s
to s + 1 (one 3-body shift), NB = ring size."""
import json, os
def load(idx):
    if os.environ.get('RINGJ'):
        R = json.load(open(os.environ['RINGJ']))[idx]
        A3 = [tuple(tuple(c) for c in x) for x in R[:3]]
        cy, cz = R[0][2][0] + R[3][2][0], R[0][2][1] + R[3][2][1]
        rot = lambda c: (cy - c[0], cz - c[1])
        return [A3, [tuple(rot(c) for c in x) for x in A3]], rot, 6
    sp, A, (cy2, cz2) = json.load(open(os.environ.get('CHAIN', 'chain4.json')))[idx]
    def r90(c):
        Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
        return ((Y + cy2) // 2, (Z + cz2) // 2)
    segs = [[tuple(tuple(c) for c in a) for a in A]]
    for s in range(3): segs.append([tuple(r90(c) for c in a) for a in segs[-1]])
    return segs, r90, 12
