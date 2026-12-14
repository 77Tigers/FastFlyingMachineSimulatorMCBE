"""Cut the max load of a PHASE=3 state, second method: rip the heaviest body type AND its spatial neighbour types,
route the heavy one first under a tight cap, then put each neighbour back under the old maximum minus one.
Keeps every improvement (real ticktime loads checked); every route run < 5 s.
python rip13b.py NA PAT [ROUNDS]   (env CORNERS)"""
import sys, os, subprocess, pickle, pathlib
import route13
NA, pat = sys.argv[1], sys.argv[2]; rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 20
S = pathlib.Path('work') / f's_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl'
def design():
    d, g, cen = route13.full(int(NA), pat)
    st = pickle.load(open(S, 'rb'))
    for b, cs in st['sol'].items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    return d, st
def loads():
    d, st = design(); per = {}
    for (b, t), (own, r, f, _) in d.loads().items():
        i = int(b[1:]) % 13; per[i] = max(per.get(i, 0), own + r + f)
    return per, len(d.check()), set(st['done'])
def neighbours(i):
    d, _ = design(); yz = lambda b: {(c[1], c[2]) for c in d.bodies[b].cells}
    A = yz(f'X{i}'); out = set()
    for j in range(26):
        if j % 13 != i and any(abs(a[0] - b[0]) + abs(a[1] - b[1]) <= 1 for a in A for b in yz(f'X{j}')): out.add(j % 13)
    return sorted(out)
def route(types, undo, cap, R):
    env = dict(os.environ, PHASE='3', R=str(R), TYPE=types, UNDO=undo, CAP=str(cap))
    try:
        r = subprocess.run([sys.executable, '-u', 'route13.py', 'route', NA, pat], env=env, capture_output=True, text=True, timeout=10)
        return 'state' in r.stdout
    except subprocess.TimeoutExpired: return False
for it in range(rounds):
    per, ne, _ = loads(); mx = max(per.values())
    heavy = [i for i, v in sorted(per.items()) if v == mx]
    print(f'round {it}: max load {mx} on', heavy, 'errors', ne, flush=True)
    progress = False
    for i in heavy:
        nb = neighbours(i); hit = False
        for cap in range(mx - 1, mx - 8, -1):
            for R in (2, 3):
                bk = S.read_bytes()
                ok = route(f'X{i}', ','.join(f'X{j}' for j in [i] + nb), cap, R)
                for j in nb:
                    if not ok: break
                    cj = mx - 1 if per[j] < mx else mx      # another heavy neighbour may stay at the maximum
                    ok = route(f'X{j}', '', cj, 2) or route(f'X{j}', '', cj, 3)
                if ok:
                    p2, ne2, done = loads()
                    ok = not ne2 and max(p2.values()) < mx or (not ne2 and p2[i] < mx and max(p2.values()) <= mx and sum(v == mx for v in p2.values()) < len(heavy))
                if ok: hit = True; break
                S.write_bytes(bk)
            if hit: break
        print(f'   X{i} with {nb}:', f'cap {cap} R{R} -> {loads()[0][i]}' if hit else 'stuck', flush=True)
        progress |= hit
    if not progress: break
per, ne, _ = loads(); print('final', max(per.values()), dict(sorted(per.items())))
