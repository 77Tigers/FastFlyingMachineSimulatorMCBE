"""Can some segments of a flyer be light enough together, x and time as they are, any lanes of SIZE x SIZE, nothing of others? together.py FLYER SEGMENTS LOAD SECONDS [SIZE] [WORKERS] [power]    Load: blocks and all pistons that ride along. power: they also feed what they feed in the flyer."""
import sys, time
sys.path.append('../pl14_theory_20261225'); import view as V
f, S, load, sec = sys.argv[1], list(map(int, sys.argv[2].split(','))), int(sys.argv[3]), float(sys.argv[4]); size = int((sys.argv[5:] or [5])[0]); wk = int((sys.argv[6:] or [2])[0])
w, W = V.world(f); some = V.freed(w, W, V.pistons(w, W)); mine = [p for p in some if p[2] & set(S)]; t = time.time()
power = {i for i, p in enumerate(mine) if V.feeder(W, w, p) <= set(S)} if 'power' in sys.argv else None
st, got, _, lay = V.solve(W, S, some, size=size, seconds=sec, workers=wk, weigh=True, limit={s: load for s in S}, power=power); print(f.split('/')[-1], S, load, f'{size} x {size}', 'with power' if power else '', st, got, f'{time.time() - t:.0f} s', flush=True)
if lay: V.show(lay)
