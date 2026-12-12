"""Ring-local rider floors (tools/hopper_ticks.py --near): every 13-tick 4-move word, uniform ring lag L (body i at
shift L*i, carriers / power only from the predecessor, itself, the successor; optionally +-2L).  < 5 s.
python lagscan.py [--far] [--hold]"""
import itertools, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools'))
import hopper_ticks as H
t0 = time.time(); far = '--far' in sys.argv; hold = '--hold' in sys.argv
gaps = sorted({min(g[i:] + g[:i] for i in range(4)) for g in itertools.product(range(2, 9), repeat=4) if sum(g) == 13})
def word(g):
    w = ['.'] * 13; t = 0
    for x in g: w[t] = 'm'; t += x
    return ''.join(w)
for g in gaps:
    row = []
    for L in range(1, 7):
        bodies = H.rotations(word(g), range(13))
        ds = {L % 13, 0, -L % 13} | ({2 * L % 13, -2 * L % 13} if far else set())
        near = {(a, b) for a in bodies for b in bodies if (int(b) - int(a)) % 13 in ds}
        H.configure(bodies, hold=hold, near=near)
        o = H.options(); bad = sum(1 for v in o.values() if not v)
        if bad: row.append(f'L{L}:-{bad}'); continue
        r = H.assign(o, 0.4); row.append(f'L{L}:{r[0] if r else "x"}')
    print(''.join(map(str, g)), word(g), ' '.join(row), f'{time.time() - t0:.1f}s', flush=True)
