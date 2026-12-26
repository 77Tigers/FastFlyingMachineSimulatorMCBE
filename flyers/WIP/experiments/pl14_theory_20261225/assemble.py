"""Puts segments together one after the other, each light enough, and begins again when one does not fit: assemble.py FLYER FIRST ORDER OUT [2p:-3 ..] --seconds 160
FIRST: segments that stay as they are in the flyer (like 1), or a state file, or - for none. ORDER like 2/0/3 or 2/0,3: what is added, a group at a time. What every step can be is drawn at random (another weight for every cell), so each try is another one; the furthest state
goes to OUT. The pistons keep what they do and their x, but for the slides (2p: the pushers of 2, 2l: its pullers); lanes and blocks are free."""
import argparse, json, os, random, subprocess, sys, time
import core as C, view as V
p = argparse.ArgumentParser(); add = p.add_argument; add('flyer'); add('first'); add('order'); add('out'); add('moved', nargs='*'); add('--seconds', type=float, default=160); add('--near', type=int, default=2); add('--below', type=int, default=3); add('--margin', type=int, default=1); add('--time', type=float, default=25); add('--jobs', type=int, default=3); add('--pl', type=int, default=14); add('--aim', type=lambda t: {int(p.split(':')[0]): int(p.split(':')[1]) for p in t.split(',')}, default={}); add('--seed', type=int, default=0); add('--plain', action='store_true', help='no weights at random, only another seed: any answer will do'); add('--width', type=int, default=2, help='so many answers of a step are tried'); a = p.parse_args()
a.shift, a.loose, a.verbose, a.off, a.hard = 0, False, False, [], True
rng = random.Random(a.seed or int(time.time())); w, W = V.world(a.flyer); every = V.freed(w, W, V.pistons(w, W)); slid = {m.split(':')[0]: int(m.split(':')[1]) for m in a.moved}; feeds = [V.feeder(W, w, q, True) for q in V.pistons(w, W)]
flat = lambda s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s}
if os.path.exists(a.first): old = json.load(open(a.first)); cells = {int(s): {tuple(c): k for c, k in v} for s, v in old['cells'].items()}; slid = {**old.get('slide', {}), **slid}
else: old, cells = None, {int(s): flat(int(s)) for s in a.first.split(',') if s != '-'}
every = [(q, x + slid.get(f"{q.victim}{'l' if q.sticky else 'p'}", 0), who, l) for q, x, who, l in every]; pinned = {i for i, p in enumerate(every) if p[2] & set(cells)}
if old:
    for i, l, x in zip([i for i in range(len(every)) if i in pinned], old['lanes'], old['xs']): every[i] = (every[i][0], x, every[i][2], tuple(l))
steps = [list(map(int, g.split(','))) for g in a.order.split('/')]; end = time.time() + a.seconds; best = 0; count = {}
def go(cells, every, k):
    global best
    if k > best:
        best = k; core = sorted(cells); index = [i for i, p in enumerate(every) if p[2] & set(core)]; some = [every[i] for i in index]; json.dump(dict(cells={s: [[c, k_] for c, k_ in v.items()] for s, v in cells.items()}, lanes=[p[3] for p in some], xs=[p[1] for p in some], core=core, slide=slid, loads=C.loads(W, core, cells, some)), open(a.out, 'w')); print('step', k, C.loads(W, core, cells, some), flush=True)
    if k == len(steps): return True
    new = steps[k]; core = sorted(set(cells) | set(new)); index = [i for i, p in enumerate(every) if p[2] & set(core)]
    spans = {s: (min(c[2] for c in flat(s)) - a.margin - a.below, max(c[2] for c in flat(s)) + a.margin) for s in new}
    for _ in range(a.width if k else 10 ** 6):
        if time.time() > end: return False
        t = time.time(); st, got, moved = C.step(W, core, new, {**cells, **{s: flat(s) for s in new}}, [every[i] for i in index], [feeds[i] for i in index], a, rng, spans); n = count.setdefault((k, st), [0, 0]); n[0] += 1; n[1] += time.time() - t
        if got is None:
            if st == 'INFEASIBLE': return False
            continue
        after = list(every)
        for i, p in zip(index, moved): after[i] = p
        if go(got, after, k + 1): return True
    return False
done = go(cells, every, 0); print('DONE' if done else 'time up', {f'{steps[k]} {st}': f'{n} x {t / n:.0f} s' for (k, st), (n, t) in sorted(count.items())})
