"""N4 extension n4_23: one body of the PL19 tight push-then-pull ring, as a prescribed-input fixture.

Source: flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer at tick 0 (bodytrack ids, period 12).
Subject B14 (mmwmmw, 13 cells: 11 slime + 2 RBs) is moved only by its own four pistons, all powered by its RBs:
pusher B11 (s0) + sticky B29 (pull s1), pusher B9 (s3) + sticky B27 (pull s4).
Removed: every other glue body.  What they did to the kept pieces is prescribed (cap 1 single-piston rides):
- B14's pistons ride the successor B17 at s2 and s5 (B14 rests then);
- the predecessor's pistons B5, B23 (wmmmmw) and B7, B25 (mmwwmm) are kept as passengers: they ride B14 in its
  moves and the removed B12 at s2, s3 (B5, B23) and s5 (B7, B25).  Without B12 they are unpowered and stay
  retracted, which is their state whenever they ride B14 in the reference.
"""
import sys, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
LIB = HERE.parents[1] / 'extension_bank_20261012' / 'contracts'
sys.path.insert(0, str(LIB))
from _n4lib import *  # noqa

SRC = ROOT / 'flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer'
KEPT = [14, 11, 29, 9, 27, 5, 7, 23, 25]
PORTS = [dict(name='S_out', role='output', body=14)]
for b in (11, 29, 9, 27):
    PORTS.append(dict(name=f'p{b}_in', role='input', body=b, prescribed=[2, 5], cap={2: 1, 5: 1}, nobase=True))
for b in (5, 23):
    PORTS.append(dict(name=f'q{b}_in', role='input', body=b, prescribed=[2], cap={2: 1}, nobase=True))
for b in (7, 25):
    PORTS.append(dict(name=f'q{b}_in', role='input', body=b, prescribed=[5], cap={5: 1}, nobase=True))

# B12's two redstone blocks stay as prescribed power inputs (they touch only B12 honey), so the passengers fire
# and are frozen exactly as in the reference.
RB12 = [(15, 2, 18), (19, 2, 18)]
for i, c in enumerate(RB12):
    PORTS.append(dict(name=f'rb12{"ab"[i]}_in', role='input', body=12, at=c, prescribed=[0, 2, 3, 5],
                      cap={0: 1, 2: 1, 3: 1, 5: 1}, nobase=True))

if __name__ == '__main__':
    out = HERE / 'out'; out.mkdir(exist_ok=True)
    res = finalize(out, 'n4_23', SRC, 0, KEPT, PORTS, extra_cells=RB12)
    f = res['facts']
    print({k: v for k, v in f.items() if k not in ('ports', 'ref_strokes')})
    for p in f['ports']:
        print(p['name'], p['role'], p['at'], p['word'], 'prescribed', p['prescribed'], 'cap', p['cap'])
    print(json.dumps(res['orders']))
