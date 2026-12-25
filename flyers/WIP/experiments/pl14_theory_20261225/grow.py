"""Puts the front back onto a lighter core: grow.py FLYER STATE SEGMENTS.. [--time 40] [--out STATE2]   SEGMENTS like 2 0 or 2,0: added one after the other (or together), each with what is there already fixed.
The pistons keep their place along x and what they do; those between a new segment and the core stay in the lanes where the core has them, all others are free."""
import core as C, view as V, argparse, json, random, time, sys
a = argparse.ArgumentParser(); add = a.add_argument; add('flyer'); add('state'); add('segments', nargs='+'); add('--pl', type=int, default=14); add('--near', type=int, default=2); add('--margin', type=int, default=1); add('--time', type=float, default=40); add('--jobs', type=int, default=6); add('--seed', type=int, default=0); add('--hard', action='store_true', help='only segments that are light enough'); add('--aim', type=lambda t: {int(p.split(':')[0]): int(p.split(':')[1]) for p in t.split(',')}, default={}); add('--below', type=int, default=0, help='so many planes more at the back'); add('--out'); add('--shift', type=int, default=0); add('--loose', action='store_true'); add('--verbose', action='store_true'); a = a.parse_args(); a.off = []
w, W = V.world(a.flyer); old = json.load(open(a.state)); cells = {int(s): {tuple(c): k for c, k in v} for s, v in old['cells'].items()}; everyone = V.freed(w, W, V.pistons(w, W)); rng = random.Random(a.seed); core = sorted(cells)
there = [i for i, p in enumerate(everyone) if p[2] & set(old.get('core', core))]; lane = dict(zip(there, old['lanes'])); place = dict(zip(there, old.get('xs') or [everyone[i][1] for i in there])); slid = old.get('slide', {}); everyone = [(p[0], place.get(i, p[1] + slid.get(f"{p[0].victim}{'l' if p[0].sticky else 'p'}", 0)), *p[2:]) for i, p in enumerate(everyone)]
for group in a.segments:
    new = list(map(int, group.split(','))); core = sorted(set(core) | set(new)); index = [i for i, p in enumerate(everyone) if p[2] & set(core)]; some = [(*everyone[i][:3], tuple(lane.get(i, everyone[i][3]))) for i in index]; feeds = [V.feeder(W, w, everyone[i], True) for i in index]
    spans = {s: (min(c[4] for c in w['cells'] if c[0] == s) - a.margin - a.below, max(c[4] for c in w['cells'] if c[0] == s) + a.margin) for s in new}
    # where the others stand now says where the new ones may be: the lanes of their pistons that are there already
    known = [tuple(lane[i]) for i in index if i in lane and everyone[i][2] & set(new)]
    some = [(*p[:3], p[3] if i in lane or not known else known[0]) for i, p in zip(index, some)]
    t = time.time(); st, got, moved = C.step(W, core, new, {**cells, **{s: {tuple(c[2:]): C.KIND.get(c[1], 'R') for c in w['cells'] if c[0] == s} for s in new}}, some, feeds, a, rng, spans)
    if got is None: print('add', new, st, f'{time.time() - t:.0f} s'); sys.exit(1)
    cells = got; lane = {i: p[3] for i, p in zip(index, moved)}
    for i, p in zip(index, moved): everyone[i] = p
    l = C.loads(W, core, cells, moved); print('add', new, st, l, f'{time.time() - t:.0f} s', flush=True)
    json.dump(dict(cells={s: [[c, k] for c, k in v.items()] for s, v in cells.items()}, lanes=[lane[i] for i in index], xs=[everyone[i][1] for i in index], core=core, loads=l, slide=slid), open(a.out or a.state + '.grown', 'w'))
V.show(([(s, k, *c) for s, v in cells.items() for c, k in v.items()], [(q.victim, q.sticky, l, x) for q, x, _, l in moved]))
