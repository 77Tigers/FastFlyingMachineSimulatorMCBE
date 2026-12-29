"""The PL14 record taken apart: every pull that one of the pushers of that segment could make instead goes back to it (backwards!), one at a time; and every segment at the front goes. How much heavier does it get? apart.py FLYER SEEDS STEPS. The difference to the record graph built the same way."""
import collections, os, sys, statistics as st
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
f, seeds, steps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); S = graphs.Space(forward.EXE, 4, 12); g, loads = graphs.look(forward.EXE, f); inner = S.inner(g); words, made = inner; n = len(words); x = forward.places((words, made), 1); os.makedirs('out/apart.d', exist_ok=True)
todo = [('as it is', inner)]
for (v, t), (how, s) in sorted(made.items()):
    s = s[1] if isinstance(s, tuple) else s
    if how != 'pull': continue
    # Any segment further back that can push it at that tick, those that push it already first.
    can = sorted({b for (a, _), (h, b) in made.items() if a == v and h == 'push'} | {b for b in range(n) if x[b] < x[v] and x[v] - x[b] < 5}, key=lambda b: (b not in {b for (a, _), (h, b) in made.items() if a == v and h == 'push'}, abs(x[v] - x[b] - 2.7)))
    b = next((b for b in can if b != v and t in S.by['push'][words[b], words[v]]), None)
    if b is None: print(f'move {t} of {v} by a pull of {s}: nobody can push it'); continue
    m = dict(made); m[v, t] = ('push', b); todo.append((f'{v} (load {loads[v]}) pushed by {b} ({loads[b]}) in place of a pull by {s} ({loads[s]})', (words, m)))
def one(j):
    k, seed = j; y = graphs.build(forward.EXE, S.graph(todo[k][1]), steps, seed, f'out/apart.d/{k}_{seed}', 1); return next_step.level(y) if y else 99
jobs = [(k, s) for k in range(len(todo)) for s in range(1, seeds + 1)]
with ThreadPoolExecutor(int(os.environ.get('JOBS', 6))) as p: got = dict(zip(jobs, p.map(one, jobs)))
base = st.mean(got[0, s] for s in range(1, seeds + 1)); print(f'{n} segments, loads {loads}; as it is, built from nothing: {base:.2f}')
for k in sorted(range(1, len(todo)), key=lambda k: -st.mean(got[k, s] for s in range(1, seeds + 1))): v = [got[k, s] - got[0, s] for s in range(1, seeds + 1)]; print(f'{st.mean(v):+.2f} +- {st.stdev(v) / len(v) ** .5:.2f}  {todo[k][0]}')
