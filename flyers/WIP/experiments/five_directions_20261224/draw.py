"""Segments of a flyer as text, slice by slice along x: draw.py EXE FLYER SEGMENT,SEGMENT..   Letters: glue of the segments in the order given (A, B ..), small ones: their power. A digit: a piston for
that segment (0 for the first), # other segments. All at tick 0 of the clock of `graph-construct timing`, so what is still catching up with the others is shown further back than it is on average."""
import sys, json, subprocess
exe, f, some = sys.argv[1], sys.argv[2], list(map(int, sys.argv[3].split(',')))
w = json.loads(subprocess.run([exe, 'world', f], capture_output=True, text=True, check=True).stdout); at = {}
for s, k, y, z, x in w['cells']: at[x, y, z] = (chr(65 + some.index(s)) if k == 'Glue' else chr(97 + some.index(s))) if s in some else '#'
for d, (y, z, x) in zip(w['pistons'], w['at']): at[x, y, z] = str(some.index(d['victim'])) if d['victim'] in some else '*'
own = [p for p, c in at.items() if c not in '#*']; low, high = [min(p[i] for p in own) for i in range(3)], [max(p[i] for p in own) for i in range(3)]
for s in some: print(chr(65 + some.index(s)), 'segment', s, 'moves at', w['segments'][s])
for x0 in range(low[0], high[0] + 1, 9):
    xs = range(x0, min(high[0] + 1, x0 + 9)); print('  '.join(f'x{x:<{high[1] - low[1] + 1}}' for x in xs))
    for z in range(low[2], high[2] + 1): print('  '.join(''.join(at.get((x, y, z), '.') for y in range(low[1], high[1] + 1)) + ' ' for x in xs))
