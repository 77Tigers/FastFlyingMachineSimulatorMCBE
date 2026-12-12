"""Drive route13.py PHASE=3 (one body type per short run, earlier ones forced) through an order, then repair each
missing body by re-routing it with its two neighbours.  Every route run is its own < 5 s solve.
python seq13.py NA PAT ORDER   (ORDER like X11,X12:3/X5,X6/X0/X1/...; ':R' = candidate radius; env CORNERS)"""
import sys, os, subprocess, pickle, pathlib
NA, pat, order = sys.argv[1], sys.argv[2], sys.argv[3].split('/')
S = pathlib.Path('work') / f's_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl'
def run(types, undo='', reset=False):
    R = os.environ.get('R', '2')
    if ':' in types: types, R = types.split(':')
    env = dict(os.environ, PHASE='3', R=R, TYPE=types, UNDO=undo, RESET='1' if reset else '')
    r = subprocess.run([sys.executable, '-u', 'route13.py', 'route', NA, pat], env=env, capture_output=True, text=True, timeout=10)
    ok = 'state' in r.stdout
    print(f'  {types:22s} undo {undo:12s} ->', 'ok' if ok else (r.stdout.strip().splitlines() or ['?'])[-1][:60], flush=True)
    return ok
done = lambda: pickle.load(open(S, 'rb'))['done'] if S.exists() else []
first = True
for t in order:
    run(t, reset=first); first = False
for rnd in range(3):
    miss = [f'X{i}' for i in range(13) if f'X{i}' not in done()]
    if not miss: break
    for m in miss:
        if m in done(): continue
        if run(m + ':3'): continue
        i = int(m[1:]); nb = [f'X{(i - 1) % 13}', f'X{(i + 1) % 13}']
        und = [b for b in nb if b in done()]
        bk = S.read_bytes()
        if not run(','.join(sorted(set(und + [m]), key=lambda b: int(b[1:]))), ','.join(und)): S.write_bytes(bk)
print('done', sorted(done(), key=lambda b: int(b[1:])), 'missing', [f'X{i}' for i in range(13) if f'X{i}' not in done()])
