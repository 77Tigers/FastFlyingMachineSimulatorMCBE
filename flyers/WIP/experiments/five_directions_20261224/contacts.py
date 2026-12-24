"""What the glue of each segment is for: contacts.py EXE FLYER..   Per segment: how many blocks its own pistons push or pull, how many of those take a push AND a pull, how many are needed at least to carry the pistons that it
brings (the fewest that touch all of them when only it moves), how many do both jobs, and what is left: glue that only connects."""
import sys, json, subprocess, collections, itertools
sys.path.insert(0, 'tools'); import exact_layout as X
exe = sys.argv[1]
for f in sys.argv[2:]:
    w = json.loads(subprocess.run([exe, 'world', f], capture_output=True, text=True).stdout); W = X.World(w); n = len(W.segments); cells = {(y, z, x): (s, k) for s, k, y, z, x in w['cells']}
    push, pull, must = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(list)
    pistons = [(W.piston(d, (d['victim'], 0, i)), tuple(at)) for i, (d, at) in enumerate(zip(w['pistons'], w['at']))]; load = collections.Counter()
    for q, (y, z, x) in pistons:
        c = (y, z, x + W.contact(q, q.roles[0]))
        while cells.get(c, (0, ''))[1] not in ('Glue', ''): c = (y, z, c[2] + 1)
        (pull if q.sticky else push)[q.victim].add(c)
        for r in q.roles:
            for t in r.track.on:
                by = collections.defaultdict(set)
                for (yy, zz, xx), (s, k) in cells.items():
                    if abs(yy - y) + abs(zz - z) <= 1 and abs(xx - x) < 12 and t in W.carried('glue' if k == 'Glue' else 'solid', s, r, (yy, zz) != (y, z), xx - x): by[s].add((yy, zz, xx))
                if len(by) == 1: s, c = next(iter(by.items())); must[s].append(frozenset(c))
    print(f.split('/')[-1])
    for s in range(n):
        glue = {c for c, (t, k) in cells.items() if t == s and k == 'Glue'}; con = push[s] | pull[s]; sets = [c for c in set(must[s]) if not c & con]
        best = next((set(k) for size in range(5) for k in itertools.combinations(sorted(set().union(*sets) if sets else ()), size) if all(set(k) & c for c in sets)), set())
        print(f'  {s}: glue {len(glue)}, other {sum(t == s for t, _ in cells.values()) - len(glue)}; contacts {len(con)} ({len(push[s])} pushed, {len(pull[s])} pulled, {len(push[s] & pull[s])} both), {len(best)} more to carry, {len(glue - con - best)} only connect')
