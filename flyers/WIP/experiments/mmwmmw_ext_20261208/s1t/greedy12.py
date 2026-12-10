"""Greedy front carriers for an open-duty ring design (relbase12.pkl): repeatedly take the open no_carrier duty with the
fewest options and add the 1-cell front body (word, material, side) that removes the most open duties with no new
checker error.  Runs until done or 4.5 s, saving after every addition (rerun to continue).
usage: python greedy12.py IN.pkl OUT.pkl [--words w1,w2,..]"""
import sys, pickle, pathlib, time, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb, sx
t0 = time.time()
d = pickle.load(open(sys.argv[1], 'rb')); OUT = sys.argv[2]
W = [''.join(w) for w in itertools.product('mw', repeat=6) if w.count('m') == 4]
ringw = {'wmmwmm', 'mwmmwm', 'mmwmmw'}
W = [w for w in W if w not in ringw]
if '--words' in sys.argv: W = sys.argv[sys.argv.index('--words') + 1].split(',')
pist = {p.name: p for p in d.pistons}
while time.time() - t0 < 4.5:
    base = d.check(); bk = {repr(e) for e in base}
    duties = [(e[2], e[1], e[3]) for e in base if e[0] == 'no_carrier']
    if not duties: print('all duties carried'); break
    best = None
    for s, t, pos in duties:
        p = pist[s]
        for q in nb(pos):
            if q == sx(pos, p.face): continue
            for w in W:
                for mat in 'SH':
                    n = f'F{len(d.bodies)}'
                    B = d.body(n, tuple(1 if c == 'm' else 0 for c in w), mat)
                    B.cells[(q[0] - B.D[t], q[1], q[2])] = ('G',)
                    e = d.check(); del d.bodies[n]
                    if any(repr(x) not in bk for x in e): continue
                    k = len(base) - len(e)
                    if best is None or k > best[0]: best = (k, w, mat, (q[0] - B.D[t], q[1], q[2]), s, t)
        if best: break   # first duty with any option (duties sorted by slot)
        if time.time() - t0 > 4.5: break
    if not best: print('stuck: no option for', duties[0]); break
    k, w, mat, c, s, t = best
    n = f'F{len(d.bodies)}'; B = d.body(n, tuple(1 if ch == 'm' else 0 for ch in w), mat); B.cells[c] = ('G',)
    print('add', n, w, mat, c, 'for', s, t, 'fixes', k, flush=True)
    pickle.dump(d, open(OUT, 'wb'))
e = d.check()
print('open', sum(1 for x in e if x[0] == 'no_carrier'), 'other', [x for x in e if x[0] != 'no_carrier'][:3], f'{time.time() - t0:.1f}s')
pickle.dump(d, open(OUT, 'wb'))
