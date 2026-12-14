"""Per-run view of a pool_slots schedule: for every run of a body (maximal block of moves), who makes each move
(piston id, kind: K = push by a piston carried in by another body, D = push by a piston that fired the slot
before (stationary double fire), R = race push by a piston riding this body, S = pull) and what the body carries.
python pool_runs.py WORD SHIFTS P [REPS]"""
import sys, pathlib, io, contextlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
import pool_slots
word, sh, P = sys.argv[1], [int(v) for v in sys.argv[2].split(',')], int(sys.argv[3])
reps = int(sys.argv[4]) if len(sys.argv) > 4 else 2
with contextlib.redirect_stdout(io.StringIO()): out = pool_slots.solve(word, sh, P, reps=reps, budget=4.5)
S = len(out[0]); S1 = len(word); N = len(sh)
W = [[word[(t - s) % S1] == 'm' for t in range(S)] for s in sh]
who = {}
for j, row in enumerate(out):
    for t, tok in enumerate(row):
        if tok[0] == 'P':
            prev = row[(t - 1) % S]; v = int(tok[1:])
            k = 'R' if prev == f'r{v}' else ('D' if prev == '--' else f'K{prev[1:]}')
            who[(v, t)] = f'p{j}:{k}'
        if tok[0] == 'S': who[(int(tok[1:]), (t + 1) % S)] = f'p{j}:S'
for b in range(N):
    t0 = next(t for t in range(S) if W[b][t] and not W[b][t - 1])
    runs, t = [], t0
    while True:
        if W[b][t % S] and not W[b][(t - 1) % S]:
            run = []
            while W[b][t % S]: run.append(t % S); t += 1
            runs.append(run)
        else: t += 1
        if t - t0 >= S: break
    print(f'body {b}:', ' | '.join(f'slots {r[0]}-{r[-1]}: ' + ' '.join(who[(b, s)] for s in r) for r in runs))
# one line per body: per slot K (kick by a piston carried in on another body), D (double fire), R (race push by a
# rider), S (pull), . (rest); then the kicks as arrows
print('\n      ' + ''.join(str(t % 10) for t in range(S)))
for b in range(N):
    print(f'body {b} ' + ''.join((who[(b, t)].split(':')[1][0] if (b, t) in who else '?') if W[b][t] else '.' for t in range(S)))
for (b, t), w in sorted(who.items(), key=lambda x: x[0][1]):
    k = w.split(':')[1]
    if k[0] == 'K': print(f'   slot {t:2d}: {w.split(":")[0]} rides body {k[1:]} (resting now) and kicks body {b}')
    if k[0] == 'D': print(f'   slot {t:2d}: {w.split(":")[0]} fired the slot before and kicks body {b} from where it stands')
