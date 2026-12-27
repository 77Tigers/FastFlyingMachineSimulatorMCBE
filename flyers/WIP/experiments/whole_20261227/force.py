"""The smallest reach that a balanced graph needs (balance.py): force.py MOVES CYCLE SEGMENTS SECONDS any|even [SPARE,.. [REACH,.. [SEED]]]"""
import sys, time; import balance as B
from functools import partial
m, c, n, sec = map(int, sys.argv[1:5]); old = B.arrows; seed = int(sys.argv[8]) if len(sys.argv) > 8 else 1; B.arrows = lambda a, b: old(a, b, sys.argv[5] == 'even')
spares = [int(x) for x in sys.argv[6].split(',')] if len(sys.argv) > 6 else (0, 1); reaches = [int(x) for x in sys.argv[7].split(',')] if len(sys.argv) > 7 else range(0, 9)
for spare in spares:
    for reach in reaches:
        t = time.time(); got = B.solve(m, c, n, seed, sec, spare, reach); print(f'{m}/{c} {n} segments, may give {spare} more, no arrow off by more than {reach}:', got if not got or got == 'none' else f'total {got[0]}, {len(got[3])} arrows', f'{time.time() - t:.0f} s', flush=True)
        if got and got != 'none': open(f'out/force_{m}_{n}_{spare}_{reach}_{seed}.t', 'w').write(B.text(c, got[1], got[3])); break
