"""Carrier front from mixed_screw_pl15: the relinked six-ring (../s1t/relbase_a.pkl: 13 cells, both RBs, load 18 once
its 12 shed duties are carried) behind the engine, as in fit.py.  For each open duty (no_carrier: sticky s at slot t),
try a glue cell beside the piston at that slot start on an engine body (any comp), joined to that body's glue by at
most N finger cells; keep checker-clean choices that stay off the engine's pistons (snapshots).
usage: [SWAP=1] [RING=PKL] [AX=dy,dz] [ONLY=s1,s2] python fit_rel.py PHI DX [--fingers N] [--scan]   (--scan: closest clean dx per phase, dx 4..16)"""
import sys, collections, pickle, time
sys.path.insert(0, '../../../../../tools'); sys.path.insert(0, '../../../../..')
import fit
from fit import engine_data, engine_pistons, finger_paths, NB, add, sub
from fastflyer import Kind
import os
RING = os.environ.get('RING', '../s1t/relbase_a.pkl')
AX = tuple(int(v) for v in os.environ.get('AX', '3,13').split(','))


def build(phi, T, comps, extra, disp):
    d = pickle.load(open(RING, 'rb'))
    if fit.SWAP:
        for b in d.bodies.values(): b.mat = 'H' if b.mat == 'S' else 'S'
    for i, (k, comp) in enumerate(comps):
        we = ''.join('m' if disp[i][j + 1] != disp[i][j] else 'w' for j in range(6))
        wr = tuple(1 if we[(r + phi) % 6] == 'm' else 0 for r in range(6))
        B = d.body(f'E{i}', wr, 'S' if k == Kind.SLIME else 'H')
        s = disp[i][phi]
        for c in comp: B.cells[sub((c[0] + s, c[1], c[2]), T)] = ('G',)
        for p, blk in extra[i]:
            if blk.kind == Kind.REDSTONE_BLOCK: B.cells[sub((p[0] + s, p[1], p[2]), T)] = ('R',)
    return d


def main(phi, dx, fingers, verbose=True, data=None):
    bl, comps, extra, snap, disp = data or engine_data()
    T = (dx,) + AX
    d = build(phi, T, comps, extra, disp)
    base = d.check()
    hard = [e for e in base if e[0] != 'no_carrier']
    if hard:
        if verbose: print('phi', phi, 'dx', dx, 'hard', collections.Counter(e[0] for e in hard))
        return None
    duties = [(e[2], e[1], e[3]) for e in base if e[0] == 'no_carrier']
    if os.environ.get('ONLY'): duties = [x for x in duties if x[0] in os.environ['ONLY'].split(',')]
    ep = engine_pistons(snap, phi, T)
    pist = {p.name: p for p in d.pistons}
    sol = {}
    for s, t, pos in duties:
        p = pist[s]; front = fit.sx(pos, p.face) if hasattr(fit, 'sx') else None
        opts = []
        for q in (add(pos, v) for v in NB):
            if q == front: continue
            for i in range(len(comps)):
                E = d.bodies[f'E{i}']
                if not E.word[t]: continue
                loc = (q[0] - E.D[t], q[1], q[2])
                if loc in E.cells: continue
                glue = {c for c, v in E.cells.items() if v[0] == 'G'}
                for path in finger_paths(loc, glue, set(E.cells), fingers):
                    E.cells[loc] = ('G',)
                    for g in path: E.cells[g] = ('G',)
                    e = d.check()
                    for g in path: del E.cells[g]
                    del E.cells[loc]
                    new = [x for x in e if x not in base]
                    fixed = not any(x[0] == 'no_carrier' and x[2] == s and x[1] == t for x in e)
                    clash = False
                    for n in range(7):
                        for c in [loc] + path:
                            w = (c[0] + E.D[n] if n < 6 else c[0] + E.D[5] + E.word[5], c[1], c[2])
                            if w in ep[n] or any(add(w, v) in ep[n] for v in NB): clash = True
                    if not new and fixed and not clash: opts.append((len(path), i, loc, tuple(path)))
        sol[(s, t)] = sorted(opts)
        if verbose: print(f'  {s}@{t}', len(opts), opts[:2])
    return d, sol


if __name__ == '__main__':
    fg = int(sys.argv[sys.argv.index('--fingers') + 1]) if '--fingers' in sys.argv else 1
    t0 = time.time()
    if '--scan' in sys.argv:
        data = engine_data()
        for phi in range(6):
            for dx in range(18, 3, -1):
                if main(phi, dx, 0, False, data) is not None: print('phi', phi, 'closest clean dx', dx); break
            if time.time() - t0 > 4.5: print('time'); break
    else:
        main(int(sys.argv[1]), int(sys.argv[2]), fg)
    print('%.1fs' % (time.time() - t0))
