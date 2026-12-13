"""Small cases of 'N_k plus a delay' with pooled hoppers (tools/pool_slots.py), bodies in a constant-lag chain
(shifts 0, d, 2d, ..; the 40/13 optimum 0,3,4,8,12 is lag 4): one < 5 s solve per lag.
python pool_cases.py WORD N P [REPS] [BUDGET]"""
import sys, pathlib, io, contextlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
import pool_slots
a = sys.argv[1:]
word, N, P = a[0], int(a[1]), int(a[2]); reps = int(a[3]) if len(a) > 3 else 2; bud = float(a[4]) if len(a) > 4 else 3
S = len(word)
for d in range(1, S // 2 + 1):
    sh = [(i * d) % S for i in range(N)]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): pool_slots.solve(word, sh, P, reps=reps, budget=bud)
    print(f'  lag {d}:', buf.getvalue().strip().splitlines()[0].split(': ', 1)[1], flush=True)
