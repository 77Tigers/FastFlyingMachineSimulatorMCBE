"""The smallest reach that a balanced graph needs (balance.py): force.py MOVES CYCLE SEGMENTS SECONDS any|even"""
import sys, time; import balance as B
from functools import partial
m, c, n, sec = map(int, sys.argv[1:5]); old = B.arrows; B.arrows = lambda a, b: old(a, b, sys.argv[5] == 'even')
for spare in (0, 1):
    for reach in range(0, 9):
        t = time.time(); got = B.solve(m, c, n, 1, sec, spare, reach); print(f'{m}/{c} {n} segments, may give {spare} more, no arrow off by more than {reach}:', got if not got or got == 'none' else f'total {got[0]}, {len(got[3])} arrows', f'{time.time() - t:.0f} s', flush=True)
        if got and got != 'none': break
