"""sigma of gen6w's w6_3_up screw, as a tie for tools/spacetime_join.py / spacetime_route: A_k <-> B_k, x + DXS(k), (y, z) rot180."""
import sys, pathlib
H = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent / 'ptp'), str(H.parent / 'hring')]
import gen6w
Sy, Sz = gen6w.SYMS['w6_3_up']
def tie(b, c):
    k = int(b[1]); dx = gen6w.DXS(k) if b[0] == 'A' else -gen6w.DXS(k)
    return ('B' if b[0] == 'A' else 'A') + b[1:], (c[0] + dx, Sy - c[1], Sz - c[2])
