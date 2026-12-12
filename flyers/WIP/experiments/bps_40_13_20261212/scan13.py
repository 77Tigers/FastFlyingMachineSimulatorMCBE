"""Rider floors (tools/hopper_ticks.py) for literal 40/13 rings: one 13-tick word with 4 moves, K bodies at chosen
shifts (shift 0 always present).  Stops at the time budget (default 4.5 s).
usage: python scan13.py K [--hold] [--startable] [--budget S] [--words GAPS,..]   (GAPS like 2425 = gaps 2,4,2,5)
--startable: some residue has no move start, so a static flyer file can hold the orbit (start at the next tick);
then every odd-parity event has to come from a release (a held sticky whose source leaves), see NOTES."""
import itertools, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools'))
import hopper_ticks as H

t0 = time.time()
K = int(sys.argv[1]); hold = '--hold' in sys.argv; startable = '--startable' in sys.argv
budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 4.5
gaps = set()
for g in itertools.product(range(2, 8), repeat=4):
    if sum(g) == 13:
        gaps.add(min(g[i:] + g[:i] for i in range(4)))
if '--words' in sys.argv:
    gaps = {tuple(int(c) for c in w) for w in sys.argv[sys.argv.index('--words') + 1].split(',')}
def word(g):
    w = ['.'] * 13; t = 0
    for x in g: w[t] = 'm'; t += x
    return ''.join(w)
res = []
for g in sorted(gaps):
    for rest in itertools.combinations(range(1, 13), K - 1):
        if time.time() - t0 > budget: break
        if startable and len({(r + x) % 13 for r in (0,) + rest for x in range(13) if word(g)[x] == 'm'}) == 13: continue
        H.configure(H.rotations(word(g), (0,) + rest), hold=hold)
        opts = H.options()
        if not all(opts.values()): continue
        r = H.assign(opts, 0.5)
        if r: res.append((r[0], ''.join(map(str, g)), (0,) + rest))
res.sort()
print(f'{len(res)} closing configs in {time.time() - t0:.1f} s (K={K}, hold={hold})')
for x in res[:12]: print(f'  floor {x[0]}  gaps {x[1]}  word {word(tuple(int(c) for c in x[1]))}  shifts {x[2]}')
