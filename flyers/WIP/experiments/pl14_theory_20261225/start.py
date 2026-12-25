"""A state for grow.py with some segments of a flyer as they are, and some pistons elsewhere along x: start.py FLYER SEGMENTS OUT [2p:-3 2l:-3 ..]   All pistons are in it that these segments need; those that were slid and belong to others get their new x when grow.py adds those (key 'slide')."""
import sys, json, core as C, view as V
f, segs, out, slides = sys.argv[1], list(map(int, sys.argv[2].split(','))), sys.argv[3], sys.argv[4:]
w, W = V.world(f); some = [p for p in V.freed(w, W, V.pistons(w, W)) if p[2] & set(segs)]; by = {m.split(':')[0]: int(m.split(':')[1]) for m in slides}
move = lambda q: by.get(f"{q.victim}{'l' if q.sticky else 'p'}", 0)
json.dump(dict(cells={s: [[c[2:], C.KIND.get(c[1], 'R')] for c in w['cells'] if c[0] == s] for s in segs}, lanes=[p[3] for p in some], xs=[p[1] + move(p[0]) for p in some], core=segs, slide=by), open(out, 'w'))
