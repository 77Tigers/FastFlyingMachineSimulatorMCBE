"""Many builds of one graph from nothing: seeds.py FLYER OUT SECONDS STEPS SEED [JOBS]   Best first, by what is above 14. Keeps the best 5 flyers. With FROM=1 it goes on from the flyer."""
import sys, os, time, threading, hunt, bank, gclimb
from concurrent.futures import ThreadPoolExecutor
f, out, seconds, steps, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; w, a, l = bank.graph(f); got = []
def one(s):
    if time.time() > end: return
    p = f'{out}/s{s}.flyer'; x = hunt.build(w, a, steps, s, p, f if os.environ.get('FROM') else None)
    if x: got.append((round(gclimb.value(w, a, x), 2), sum(max(0, y - 14) for y in x), x, s))
with ThreadPoolExecutor(int(sys.argv[6]) if sys.argv[6:] else 2) as ex: list(ex.map(one, range(seed, seed + 5000)))
got.sort(); print(len(got), 'builds'); [print(*g) for g in got[:8]]
for _, _, _, s in got[5:]: os.remove(f'{out}/s{s}.flyer')
