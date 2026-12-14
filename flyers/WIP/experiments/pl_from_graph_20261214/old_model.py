"""Replaced by viewer/graph/estimate.js and tools/graph_pl.mjs. Predict the PL of a flyer from its carry graph alone (no block positions).

    python old_model.py FLYER.flyer                  graph read from a flyer (tools/carry_graph.py), with its real loads
    python old_model.py --cycle 12 --moves 4 "A>B 3" "B<A 1" ...

In a typed graph "A>B 3" means A brings pistons that push B 3 times per cycle, and "A<B 1" means A brings
pistons that pull B once. Cycle is in rt. Moves per cycle are read off the arrows when --moves is missing.

Model (fitted on flyers/bank, see flyers/WIP/experiments/pl_from_graph_20261214/NOTES.md). u = moves per 2 rt.
  offset   A pushed segment has a contact exactly 1 + 2u ahead of a glue cell of the segment that brought the
           piston, a pulled one 1 + 2u behind it (positions averaged over a cycle, moving with the flyer).
  length   Going round a loop these offsets must cancel; what is left over is covered by long segments.
  load     pistons + glue and power. pistons = max(pistons it brings, moves - 1). Glue and power = FLAT * moves;
           a segment longer than 1 adds LONG * moves, because the pistons that act on it and the ones it
           carries then sit at different ends and cannot share glue, and BLOCK per extra block of length.
Best case (BLOCK 0) is what records reach: one bank flyer beats it, by 1. Typical is the fitted BLOCK. Neither is a
proof, and neither says that the timing or the geometry can be built.
One integer program picks all lengths at once so that the heaviest segment is as light as possible.
It assumes that segments rest for two slots (4 rt) in a row; words like mmw need hopping pistons, cost more, and are only flagged.
"""
import os, re, sys
from collections import defaultdict
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

FLAT, LONG, BLOCK = 2.0, 1.0, 0.0   # best case: whole numbers, not fitted
TYPICAL = 2.0, .97, .66            # fitted on the best bank flyer of every graph


def lengths(n, arrows, moves, cycle, par=None, limit=5.0):
    """arrows: (src, dst, +1 push / -1 pull, count). Returns dict(pl, load, length, pistons, loose, proven)."""
    flat, long_, block = np.array((FLAT, LONG, BLOCK) if par is None else par) * (moves, moves, 1)
    step = 1 + 4 * moves / cycle
    arrows = [a for a in arrows if a[0] != a[1]]
    out = np.zeros(n)
    nb = defaultdict(list)
    for s, t, sign, k in arrows:
        out[s] += k
        nb[s].append((t, sign * step)); nb[t].append((s, -sign * step))
    pistons = np.maximum(out, moves - 1)
    # Cells sit on whole blocks, so an arrow fixes where its two segments are modulo 1.
    frac, loose = [None] * n, set()
    for r in range(n):
        if frac[r] is not None: continue
        frac[r], todo = 0.0, [r]
        while todo:
            a = todo.pop()
            for b, d in nb[a]:
                if frac[b] is None: frac[b] = (frac[a] + d) % 1; todo.append(b)
    for i, (s, t, sign, k) in enumerate(arrows):
        gap = (frac[s] + sign * step - frac[t]) % 1
        if min(gap, 1 - gap) > 1e-6: loose.add(i)
    # x = whole part of each back end, length - 1, is it long?, heaviest load
    N, top, rows, lo, hi = 3 * n + 1, 20, [], [], []
    def row(terms, a, b):
        r = np.zeros(N)
        for j, v in terms: r[j] += v
        rows.append(r); lo.append(a); hi.append(b)
    for i, (s, t, sign, k) in enumerate(arrows):
        d, e = sign * step - frac[t] + frac[s], .5 if i in loose else 1e-6
        row([(t, 1), (s, -1), (n + s, -1)], -np.inf, d + e)      # back of dst is not too far ahead of front of src
        row([(t, 1), (n + t, 1), (s, -1)], d - e, np.inf)        # front of dst is not too far behind back of src
    for i in range(n):
        row([(n + i, 1), (2 * n + i, -top)], -np.inf, 0)
        row([(n + i, block), (2 * n + i, long_), (3 * n, -1)], -np.inf, -(flat + pistons[i]))
    c = np.r_[np.zeros(n), np.full(n, 1e-3), np.zeros(n), 1]
    r = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=np.r_[np.ones(3 * n), 0],
             bounds=Bounds(np.r_[np.full(n, -60), np.zeros(2 * n), 0], np.r_[np.full(n, 60), np.full(n, top), np.ones(n), np.inf]),
             options=dict(time_limit=limit))
    if r.x is None: return None
    extra = np.round(r.x[n:2 * n])
    load = flat + pistons + long_ * (extra > 0) + block * extra
    return dict(pl=float(load.max()), load=load, length=extra + 1, pistons=pistons, loose=[arrows[i] for i in loose],
                proven=r.status == 0)


def main(a):
    cycle = moves = None
    specs, files = [], []
    i = 0
    while i < len(a):
        if a[i] == '--cycle': cycle = int(a[i + 1]); i += 2
        elif a[i] == '--moves': moves = float(a[i + 1]); i += 2
        elif a[i].endswith('.flyer'): files.append(a[i]); i += 1
        else: specs.append(a[i]); i += 1
    jobs = []
    if specs:
        names, arrows = [], []
        for s in specs:
            m = re.fullmatch(r'\s*(\w+)\s*([<>])\s*(\w+)\s+([\d.]+)\s*', s)
            if not m: raise SystemExit(f'cannot read {s!r}: write for example "A>B 3" or "A<B 1"')
            for nm in (m[1], m[3]):
                if nm not in names: names.append(nm)
            arrows.append((names.index(m[1]), names.index(m[3]), 1 if m[2] == '>' else -1, float(m[4])))
        got = [sum(x[3] for x in arrows if x[1] == k) for k in range(len(names))]
        moves = moves or max(got)
        if cycle is None: raise SystemExit('--cycle RT is needed')
        for nm, g in zip(names, got):
            if abs(g - moves) > .05: print(f'note: {nm} receives {g:g} pushes and pulls per cycle, not {moves:g}')
        jobs.append(('graph', names, arrows, moves, cycle, None))
    for f in files:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import carry_graph
        g = carry_graph.steady(f)
        names = [n['id'] for n in g['nodes']]
        arrows = [(names.index(e['src']), names.index(e['dst']), 1 if e['kind'] == 'push' else -1, e['moves'])
                  for e in g['edges'] if e['moves'] >= .05]
        jobs.append((f, names, arrows, g['nodes'][0]['moves'], 2 * g['period_slots'], [n['max_load'] for n in g['nodes']]))
    for name, names, arrows, m, cyc, real in jobs:
        r, typical = lengths(len(names), arrows, m, cyc), lengths(len(names), arrows, m, cyc, TYPICAL)
        if r is None: print(f'{name}: no layout found'); continue
        print(f"{name}: best case PL {r['pl']:.0f}, typical {typical['pl']:.0f}" + (f' (real {max(real)})' if real else '')
              + f"   {10 * m / cyc:.2f} bps" + ('' if r['proven'] else '   (time limit: maybe lower)'))
        if cyc / 2 - m < 2: print('  resting only one slot at a time needs hopping pistons: expect a higher PL')
        for s, t, sign, k in arrows:
            if sign < 0 and k > 1 and s != t:
                print(f'  {names[s]} pulls {names[t]} {k:g} times: almost no bank flyer pulls more than once along one arrow, use more pullers')
        for s, t, sign, k in r['loose']:
            print(f"  {names[s]} -> {names[t]} {'push' if sign > 0 else 'pull'}: its loop does not close at this cycle, so it needs an odd offset")
        for j, nm in enumerate(names):
            print(f"  {nm}: load {r['load'][j]:.0f}" + (f' (real {real[j]})' if real else '')
                  + f", length {r['length'][j]:.0f}, rides {r['pistons'][j]:.0f} pistons")


if __name__ == '__main__':
    main(sys.argv[1:])
