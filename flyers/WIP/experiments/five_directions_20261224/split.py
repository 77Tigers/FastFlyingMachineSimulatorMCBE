"""What the blocks of a flyer are for, per segment and per push: split.py EXE FLYER..
contact: glue that a piston pushes or pulls; carry: other glue that has to carry a piston; rest: glue for neither; power: redstone, rods, observers.
sharing: how many pistons use one block of that kind on average."""
import collections, json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'tools'))
from concurrent.futures import ThreadPoolExecutor
import exact_layout as X
exe, *files = sys.argv[1:]
def one(f):
    got = subprocess.run([exe, 'world', f], capture_output=True, text=True)
    if got.returncode: return f'{f}: {got.stderr.strip()[:100]}'
    w = json.loads(got.stdout); W = X.World(w); n = len(W.segments); kind = {}; lanes = collections.defaultdict(list)
    for s, k, y, z, x in w['cells']: kind[y, z, x, s] = 'glue' if k == 'Glue' else 'power'; lanes[y, z].append((x, s, k))
    contact, carry, fire = [collections.Counter() for _ in range(3)]; carriers = []; seen = collections.Counter(); powered = collections.Counter()
    for d, (y, z, x) in zip(w['pistons'], w['at']):
        q = X.Piston(W.c, d); key = json.dumps([d['victim'], d['sticky'], d['roles']]); r = q.roles[seen[key] % len(q.roles)]; seen[key] += 1
        base = x + W.contact(q, r)
        while (y, z, base, q.victim) in kind and kind[y, z, base, q.victim] != 'glue': base += q.face
        if (y, z, base, q.victim) in kind: contact[y, z, base, q.victim] += 1
        near = [(side, X_, s, k, (yy, zz, X_, s)) for side, (yy, zz) in [(False, (y, z))] + [(True, (y + a, z + b)) for a, b in X.SIDES] for X_, s, k in lanes[yy, zz] if abs(X_ - x) <= 40]
        only = collections.defaultdict(set)
        for side, x2, s, k, at in near:
            if k == 'Glue':
                for t in W.carried('glue', s, r, side, x2 - x): only[t].add(at)
            else:
                on = X.PULSE if k.startswith('Obs') else X.STILL
                if (W.fires((X.POWER, on), s, q, r, side, x2 - x, r.shots[0])): fire[at] += 1; powered[id(d)] += 1
        for t in r.track.on:
            if len(only[t]) == 1: carry[next(iter(only[t]))] += 1
        carriers.append(len({s for t in r.track.on for _, _, _, s in only[t]}))
    glue = [k for k, v in kind.items() if v == 'glue']; m = len(w['segments'][0]); p = len(w['pistons'])
    con = [g for g in glue if g in contact]; car = [g for g in glue if g not in contact and g in carry]; rest = [g for g in glue if g not in contact and g not in carry]
    power = [k for k, v in kind.items() if v == 'power']
    both = sum(g in carry for g in con)
    return f"{os.path.basename(f):42} m={m:3} n={n:3} per piston: contact {len(con)/p:.2f} (of which carry too {both/p:.2f}) carry {len(car)/p:.2f} rest {len(rest)/p:.2f} power {len(power)/p:.2f} = {len(kind)/p:.2f}; pistons per power block {sum(fire.values())/max(1,len(fire)):.2f}"
print(*ThreadPoolExecutor(6).map(one, files), sep='\n')
