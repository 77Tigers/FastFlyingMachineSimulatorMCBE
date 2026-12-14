"""connectability of each body's fixed cells through its candidate cells (ignoring conflicts): python conn13.py NA PAT"""
import sys, pickle, route13
from ticktime import nb
NA, pat = int(sys.argv[1]), sys.argv[2]
d, g, cen = route13.full(NA, pat)
for i in range(13):
    b = route13.nm(i); B = d.bodies[b]
    C = {c for (bb, c) in pickle.load(open(f'work/c_{NA}_{pat}_{i}.pkl', 'rb')) if bb == b}
    cells = set(B.cells) | C
    glue = lambda p: p not in B.cells or B.cells[p][0] == 'G'
    root = next(p for p, k in B.cells.items() if k[0] == 'G')
    seen = {root}; st = [root]
    while st:
        u = st.pop()
        if not glue(u): continue
        for v in nb(u):
            if v in cells and v not in seen: seen.add(v); st.append(v)
    bad = [(p, B.cells[p]) for p in B.cells if p not in seen]
    print(b, len(C), 'unreachable fixed:', bad)
