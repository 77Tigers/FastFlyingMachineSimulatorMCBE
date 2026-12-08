"""Kit layouts around a victim (victim frame columns: S (0,0), L1 (1,0), L2 (0,1), S' (1,1)).
Offsets per victim class (slot-0 frame, from kit.py): E pusher S'/pL: eP, in-lane: eP-1; E sticky S'/S: eS;
C pusher S'/pL: cP; C sticky S/S': cS."""
from nb import G, OBS
from chain import Dc
OFF = {1: dict(eP=-2, eS=2, cP=-2, cS=2), 2: dict(eP=-2, eS=2, cP=-1, cS=3), 0: dict(eP=-3, eS=1, cP=-2, cS=2)}
# E = X0 (class 0) around X1 (class 1); C = X0 around X-1 (class 2)
def obs_x(vclass, cS):
    """slot-0 x of an E observer (class vclass+2) that meets the C sticky pad (class vclass+1, slot-0 x cS) in the
    victim's fire slot vclass+1."""
    f = vclass + 1
    e, c = (vclass + 2) % 3, (vclass + 1) % 3
    return cS + Dc(c)[f] - Dc(e)[f]
VARIANTS = {
    # name: (E cells, C cells, target column for the hard-powered C sticky pad)
    'ii':  (lambda o: [('L1', o['eP'] - 1), ('L2', o['eP'] - 1), ("S'", o['eS'])], lambda o: [("S'", o['cP']), ('S', o['cS'])], 'S'),
    'i':   (lambda o: [("S'", o['eP']), ("S'", o['eS'])], lambda o: [('pL1a', o['cP']), ('pL2b', o['cP']), ('S', o['cS'])], 'S'),
    'iii': (lambda o: [("S'", o['eP']), ('S', o['eS'])], lambda o: [('pL1a', o['cP']), ('pL2b', o['cP']), ("S'", o['cS'])], "S'"),
    'iv':  (lambda o: [('L1', o['eP'] - 1), ('L2', o['eP'] - 1), ('S', o['eS'])], lambda o: [("S'", o['cP']), ("S'", o['cS'])], "S'"),
}
COL = {'S': (0, 0), 'L1': (1, 0), 'L2': (0, 1), "S'": (1, 1), 'pL1a': (2, 0), 'pL1b': (1, -1), 'pL2a': (-1, 1), 'pL2b': (0, 2)}
# observer columns next to the target column (not lanes) and facing direction index (DIRS: 2 +y 3 -y 4 +z 5 -z)
OBSCOL = {'S': [((-1, 0), 2), ((0, -1), 4)], "S'": [((2, 1), 3), ((1, 2), 5)]}
