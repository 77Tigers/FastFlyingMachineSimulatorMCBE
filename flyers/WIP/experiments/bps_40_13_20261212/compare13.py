"""Model (tools/ticktime.py design pickle) vs simulator, tick by tick: exports the start tick G, runs fastflyer-sim
for k ticks and compares every block (kind, moving flag, piston state) with the model's state at G + k.
python compare13.py PKL G [K] [LIMIT]"""
import sys, pickle, pathlib, subprocess, collections
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT))
from fastflyer import Flyer
d = pickle.load(open(sys.argv[1], 'rb')); G = int(sys.argv[2]); K = int(sys.argv[3]) if len(sys.argv) > 3 else 6
lim = int(sys.argv[4]) if len(sys.argv) > 4 else 60
exe = ROOT / 'target' / 'release' / 'fastflyer-sim.exe'
W = pathlib.Path('work'); src = W / 'cmp_start.flyer'; d.to_flyer(G, limit=lim).save(src)
def cells(f): return {p: (b.kind.name, b.moving, b.state) for p, b in f.blocks()}
def model(t):
    q, r = divmod(t, d.T); f = d.to_flyer(r, limit=lim)
    return {(p[0] + q * d.dx,) + tuple(p[1:]): v for p, v in cells(f).items()}, r, q
for k in range(1, K + 1):
    out = W / 'cmp_out.flyer'
    r = subprocess.run([str(exe), str(src), str(out), str(k)], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); break
    S = cells(Flyer.load(out)); M, rr, q = model(G + k)
    # align: the saved file may be translated by whole chunks
    votes = collections.Counter()
    Ms = [p for p, v in M.items() if v[0] in ('OBSERVER', 'REDSTONE_BLOCK')][:20]
    Ss = [p for p, v in S.items() if v[0] in ('OBSERVER', 'REDSTONE_BLOCK')]
    for a in Ms:
        for b in Ss: votes[(b[0] - a[0], b[1] - a[1], b[2] - a[2])] += 1
    best = (0, votes.most_common(1)[0][0])
    sh = best[1]; S2 = {(p[0] - sh[0], p[1] - sh[1], p[2] - sh[2]): v for p, v in S.items()}
    occ, _ = d.state(d.pistons, rr)
    name = lambda p: (lambda it: it[1] if it else '?')(occ.get((p[0] - q * d.dx,) + tuple(p[1:])))
    diff = [(p, M.get(p), S2.get(p)) for p in sorted(set(M) | set(S2)) if M.get(p) != S2.get(p)]
    print(f'tick {G + k} (k={k}): {len(diff)} differences')
    for p, m, s in diff[:12]: print('   ', p, 'model', m, name(p), '| sim', s)
    if diff: break
