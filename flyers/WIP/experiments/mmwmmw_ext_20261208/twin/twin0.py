"""Sanity: two copies of the PL15 mixed screw, the second rot180 about x and 3 slots ahead, far apart."""
import sys; sys.path.insert(0, '../../../../..')
from fastflyer import Flyer
E = Flyer.load('eng.flyer'); O = Flyer.load('eng_t6.flyer')
O.mirror('y'); O.mirror('z')
(ex0, ey0, ez0), (ex1, ey1, ez1) = E.bounds(); (ox0, oy0, oz0), (ox1, oy1, oz1) = O.bounds()
dy = int(sys.argv[1]) if len(sys.argv) > 1 else 40
# O's rear at tick 6 is 2 ahead of E's rear at tick 0
E.paste(O, (ex0 + 2 - ox0, ey1 + dy - oy0, ez0 - oz0))
E.push_limit = 15
E.save(sys.argv[2] if len(sys.argv) > 2 else 'twin0.flyer')
print(E.bounds())
