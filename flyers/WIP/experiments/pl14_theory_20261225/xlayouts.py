"""All ways to build the busy segment X of a push loop at PL14, nothing else around it: xlayouts.py OUT.jsonl SECONDS [--radius 2] [--reach 0] [--loose-front]
X as segment 4 of loop_of_3_two_at_15: pushed three times by B and pulled by the first front segment, brings the three pushers of S, those of the front segment and the puller of B: 7 pistons ride with it, so 7 blocks are left. Every answer is one line: blocks, and lane and x of every
piston that has to do with X. Turned and mirrored ones count once. It ends with 'all' if there are no more."""
import argparse, itertools, json, os, random, sys, time, types
import core as C, view as V
from ortools.sat.python import cp_model
p = argparse.ArgumentParser(); add = p.add_argument; add('out'); add('seconds', type=float); add('--radius', type=int, default=2); add('--jobs', type=int, default=3); add('--stiff', action='store_true', help='planes of all pistons as in the flyer'); a = p.parse_args(); end = time.time() + a.seconds
w, W = V.world('../../../bank/pl15/loop_of_3_two_at_15.flyer'); every = V.pistons(w, W); index = [i for i, q in enumerate(every) if 4 in q[2]]; feeds = [V.feeder(W, w, every[i]) for i in index]; some = [V.freed(w, W, every)[i] for i in index]
own = [i for i, q in enumerate(some) if q[0].victim == 4 and not q[0].sticky]; front = [i for i, q in enumerate(some) if q[0].victim == 2]; pull = [i for i, q in enumerate(some) if q[0].victim == 4 and q[0].sticky]
some = [(q, x, who, (0, n)) for n, (q, x, who, _) in enumerate(some)]; slides = {i: range(1) for i in range(len(some))}
if not a.stiff: slides |= {i: range(-1, 2) for i in front} | {i: range(-2, 3) for i in pull}
lanes = [l for l in itertools.product(range(-a.radius, a.radius + 1), repeat=2) if abs(l[0]) + abs(l[1]) <= a.radius]; hold = {}
def extra(M, place, glue, solid, mine):
    hold.update(M=M, place=place, glue=glue, solid=solid); M.add(sum(v for c, v in place[own[0]].items() if c[:2] == (0, 0)) == 1)
    kinds = {}
    for i, q in enumerate(some): kinds.setdefault((id(q[0]), q[1]), []).append(i)
    for g in kinds.values():
        for i, j in zip(g, g[1:]):
            if i != own[0]: M.add(sum(n * v for n, v in enumerate(place[i].values())) < sum(n * v for n, v in enumerate(place[j].values())))
flat = {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == 4}; spans = {4: (min(c[2] for c in flat) - 1, max(c[2] for c in flat) + 1)}
b = types.SimpleNamespace(near=0, margin=0, shift=0, lanes=lanes, slides=slides, extra=extra, pl=14, aim={}, loose=False, off=[], verbose=False, time=60, jobs=a.jobs, hard=True, plain=True)
st, cells, moved = C.step(W, [4], [4], {4: {}}, some, feeds, b, random.Random(1), spans); print(st, flush=True)
TURNS = [(1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0), (1, 0, 0, -1), (-1, 0, 0, 1), (0, 1, 1, 0), (0, -1, -1, 0)]
kind = lambda i: (some[i][0].victim, some[i][0].sticky)
def images(blocks, pistons):
    """The same layout turned, mirrored and moved so that each of its own pushers in turn is in the middle."""
    for A, B, D, E in TURNS:
        turn = lambda y, z: (A * y + B * z, D * y + E * z)
        for o in [turn(*l[:2]) for k, l in pistons if k == (4, False)]:
            at = lambda c: (turn(*c[:2])[0] - o[0], turn(*c[:2])[1] - o[1], c[2]); yield sorted((g, at(c)) for g, c in blocks), sorted((k, at(l)) for k, l in pistons)
M, place, glue, solid = (hold[k] for k in ('M', 'place', 'glue', 'solid')); S = cp_model.CpSolver(); S.parameters.num_workers = a.jobs; S.parameters.random_seed = 5; seen, n = set(), 0
def ban(blocks, pistons):
    """No answer with these blocks and pistons again, and none of its images."""
    for bs, ps in images(blocks, pistons):
        vs = [(glue if g == 'G' else solid).get((4, *c)) for g, c in bs]; need = {}
        for k, l in ps: need.setdefault(k, []).append(l)
        if any(v is None for v in vs): continue
        ok = True; at = []
        for k, ls in need.items():
            its = [i for i in range(len(some)) if kind(i) == k]
            for l in ls:
                vs2 = [place[i][l] for i in its if l in place[i]]
                if not vs2: ok = False; break
                z = M.new_bool_var(''); M.add_max_equality(z, vs2); at.append(~z)
        if ok: M.add_bool_or(*[~v for v in vs], *at)
if os.path.exists(a.out):
    for l in open(a.out):
        o = json.loads(l)
        if 'blocks' in o: ban([(g, tuple(c)) for g, c in o['blocks']], [(tuple(k), tuple(x)) for k, x in o['pistons']]); n += 1
out = open(a.out, 'a')
while time.time() < end:
    S.parameters.max_time_in_seconds = max(5, end - time.time()); st = S.solve(M)
    if st == cp_model.INFEASIBLE: print('all', n); out.write(json.dumps(dict(all=n)) + '\n'); break
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): break
    blocks = [('G' if S.value(glue[k]) else 'r', k[1:]) for k in glue if S.value(glue[k]) or S.value(solid[k])]; pistons = [(kind(i), next(c for c, v in at.items() if S.value(v))) for i, at in enumerate(place)]
    out.write(json.dumps(dict(blocks=blocks, pistons=pistons)) + '\n'); out.flush(); n += 1; ban(blocks, pistons)
print(n, 'ways so far')
