import sys, time
sys.argv, args = sys.argv[:1], sys.argv[1:]
exec(open('scan3.py').read().split("cands = []")[0])
from amap import allowed, comps
from join import NB6
delta = tuple(int(v) for v in args[0].split(',')); var = args[1]; oc = int(args[2])
t = build_kit(delta, var, oc)
ok, tt = allowed(t, delta)
print('allowed', len(ok))
for c in comps(t):
    nbr = {add(p, d) for p in c for d in NB6} - set(t)
    print(sorted((p, t[p][0]) for p in c), 'allowed nbrs', sorted(nbr & ok))
# components of allowed graph containing terminals
allc = set(ok) | set(t)
seen = {}
cid = 0
for s in t:
    if s in seen: continue
    cid += 1; q = [s]; seen[s] = cid
    while q:
        p = q.pop()
        for d in NB6:
            r = add(p, d)
            if r in allc and r not in seen and (t.get(p, G) == G or t.get(r, G) == G):
                seen[r] = cid; q.append(r)
print({p: seen[p] for p in t})
