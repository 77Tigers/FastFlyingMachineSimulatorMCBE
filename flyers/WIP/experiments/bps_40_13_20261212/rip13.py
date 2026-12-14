"""Cut the max load of a PHASE=3 state: repeatedly re-route the heaviest body type (alone, then with its two
neighbours) under a load cap one below the current maximum; keeps every improvement.  Each route run < 5 s.
python rip13.py NA PAT [ROUNDS]   (env CORNERS)"""
import sys, os, subprocess, pickle, pathlib, shutil
import route13
NA, pat = sys.argv[1], sys.argv[2]; rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 20
S = pathlib.Path('work') / f's_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl'
def loads():
    d, g, cen = route13.full(int(NA), pat)
    st = pickle.load(open(S, 'rb'))
    for b, cs in st['sol'].items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    L = d.loads(); per = {}
    for (b, t), (own, r, f, _) in L.items():
        i = int(b[1:]) % 13; per[i] = max(per.get(i, 0), own + r + f)
    return per, len(d.check())
def run(types, cap, R, want):
    env = dict(os.environ, PHASE='3', R=str(R), TYPE=types, UNDO=types, CAP=str(cap))
    bk = S.read_bytes()
    try:
        r = subprocess.run([sys.executable, '-u', 'route13.py', 'route', NA, pat], env=env, capture_output=True, text=True, timeout=10)
        ok = 'state' in r.stdout
    except subprocess.TimeoutExpired: ok = False
    if ok:
        per, ne = loads()
        i = int(types.split(',')[0][1:]) if types.count(',') != 2 else int(types.split(',')[1][1:])
        if ne or per[i] > want: ok = False      # the router's rider count is a lower bound: check the real load
    else: return None
    if not ok: S.write_bytes(bk)
    return ok
for it in range(rounds):
    per, ne = loads(); mx = max(per.values())
    heavy = [i for i, v in sorted(per.items()) if v == mx]
    print(f'round {it}: max load {mx} on', heavy, 'errors', ne, flush=True)
    progress = False
    for i in heavy:
        a, c = f'X{(i - 1) % 13}', f'X{(i + 1) % 13}'
        for types, R in ((f'X{i}', 2), (f'X{i}', 3), (f'X{i}', 4), (f'X{i},{a}', 2), (f'X{i},{c}', 2), (f'X{i},{a}', 3), (f'X{i},{c}', 3), (f'{a},X{i},{c}', 2)):
            hit = False
            for cap in range(mx - 1, mx - 6, -1):    # the router undercounts chained riders: tighten until real load drops
                r = run(types, cap, R, mx - 1)
                if r is None: break
                if r: hit = True; break
            if hit: print(f'   {types} R{R} cap {cap} -> below {mx}', flush=True); progress = True; break
        else: print(f'   X{i}: stuck at {mx}', flush=True)
    if not progress: break
per, ne = loads(); print('final', max(per.values()), per)
