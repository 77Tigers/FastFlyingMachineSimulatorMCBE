"""cold.py for small flyers (3 to 9 segments): from flyers built with 1 x the steps, on with 0.5 x, at the usual start heat 2 / segments (at most 0.5) or 0.6 / segments. cold_small.py EXE SEEDS GRAPHS_AT_MOST"""
import glob, math, os, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, seeds, most = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); os.makedirs('out/small', exist_ok=True); rng = random.Random(5); todo = sorted(glob.glob(os.path.join(compare.ROOT, 'flyers/bank/pl*/*.flyer'))); rng.shuffle(todo); some = []
for f in todo:
    if len(some) >= most: break
    try: g = graphs.look(exe, f)[0]
    except Exception: continue
    if g and 3 <= len(g[0]) <= 9 and 10 * g[0][0].count('1') / len(g[0][0]) >= 2: t = f'out/small/{os.path.basename(f)[:-6]}.t'; open(t, 'w', newline='\n').write(graphs.text(g)); some.append((t, len(g[0]), sum(w.count('1') for w in g[0])))
def build(t, steps, s, out, start=None, heat=None):
    l = graphs.loads_in(subprocess.run([exe, 'build', '--timing', t, *(['--from', start] if start else []), '--steps', str(steps), '--seed', str(s), '-o', out], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', **({'HEAT': str(heat)} if heat else {}))).stdout); return next_step.level(l) if l else None
def one(job):
    (t, n, moves), s = job; usual = int(4e6 / (40 + moves)); a = f'{t[:-2]}_{s}.flyer'; first = build(t, usual, s, a)
    return first and [first] + [build(t, usual // 2, 100 + s, a + f'.{k}.flyer', a, h) for k, h in enumerate((None, .6 / n))]
with ThreadPoolExecutor(2) as pool: got = list(pool.map(one, [(x, s) for x in some for s in range(1, seeds + 1)]))
d = []
for i, (t, n, _) in enumerate(some):
    v = [r for r in got[i * seeds:(i + 1) * seeds] if r and None not in r]
    if v: d.append(st.mean(r[2] - r[1] for r in v)); print(f'{os.path.basename(t):44} {n} segments: built {st.mean(r[0] for r in v):.2f}, usual {st.mean(r[1] for r in v):.2f}, colder {st.mean(r[2] for r in v):.2f}', flush=True)
print(f'colder {st.mean(d):+.3f} +- {st.stdev(d) / math.sqrt(len(d)):.3f}, lighter {sum(x < -1e-9 for x in d)}, heavier {sum(x > 1e-9 for x in d)} of {len(d)}')
