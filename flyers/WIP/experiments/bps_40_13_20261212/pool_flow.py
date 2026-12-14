"""Who pushes whom in a pool_slots schedule: for every fire, the body that carried the piston into it (or '-' if
it was frozen/idle before) and the victim; race pushes (carrier = victim, the victim moved the slot before) and
pulls counted; then where the piston goes after the fire.  python pool_flow.py WORD SHIFTS P [REPS]"""
import sys, pathlib, io, contextlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
import pool_slots
word, sh, P = sys.argv[1], [int(v) for v in sys.argv[2].split(',')], int(sys.argv[3])
reps = int(sys.argv[4]) if len(sys.argv) > 4 else 2
for k in sys.argv[5:]:
    if k.startswith('--carriers='): pool_slots.CARRIERS = int(k.split('=')[1])
with contextlib.redirect_stdout(io.StringIO()): out = pool_slots.solve(word, sh, P, reps=reps, budget=4.5)
if not out: sys.exit('no schedule')
S = len(out[0]); fl = collections.Counter(); kind = collections.Counter(); after = collections.Counter()
for row in out:
    for t, tok in enumerate(row):
        if tok[0] in 'PS':
            prev = row[(t - 1) % S]; nxt = row[(t + 2) % S]
            c = prev[1:] if prev[0] == 'r' else '-'
            v = tok[1:]
            k = 'pull' if tok[0] == 'S' else ('race push' if c == v else 'push')
            kind[k] += 1; fl[(c, v, k)] += 1
            after[(v, nxt[1:] if nxt[0] == 'r' else nxt)] += 1
print('fire kinds', dict(kind))
print('carrier -> victim (count):')
for (c, v, k), n in sorted(fl.items()): print(f'   body {c} -> body {v}  {k:9s} x{n}')
print('victim -> next carrier after the fire:', sorted(after.items()))
