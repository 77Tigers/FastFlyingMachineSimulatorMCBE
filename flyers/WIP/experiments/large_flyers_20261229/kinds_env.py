"""Compares settings of a test builder (variables, slow.patch): kinds_env.py EXE TIMINGS_OUT SEEDS(100-103) KIND.. -- NAME..; KIND `now` or VARIABLE=VALUE. The usual steps, 8 builders, two at a time. Lines go to TIMINGS_OUT/kinds.jsonl."""
import collections, concurrent.futures, json, math, os, statistics as st, subprocess, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
cut = sys.argv.index('--'); exe, out, (begin, end), kinds, names = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3].split('-')), sys.argv[4:cut], sys.argv[cut + 1:]
def one(job):
    n, seed, kind = job; words = [l for l in open(f'{out}/{n}.t') if l.startswith('word')]; path = f'{out}/kind_{n}_{kinds.index(kind)}_{seed}.flyer'; began = time.time()
    said = subprocess.run([exe, 'build', '--timing', f'{out}/{n}.t', '--steps', str(4_000_000 // (40 + sum(w.count('1') for w in words))), '--seed', str(seed), '-o', path], capture_output=True, text=True, env=dict(os.environ, **({} if kind == 'now' else dict([kind.split('=')])))).stdout
    if os.path.exists(path): os.remove(path)
    return dict(graph=n, size=len(words), seed=seed, kind=kind, loads=graphs.loads_in(said) if '(0 problems)' in said else None, seconds=round(time.time() - began, 2))
got = collections.defaultdict(list)
with concurrent.futures.ThreadPoolExecutor(2) as pool, open(f'{out}/kinds.jsonl', 'a') as f:
    for r in pool.map(one, [(n, s, k) for s in range(begin, end) for n in names for k in kinds]): f.write(json.dumps(r) + '\n'); f.flush(); got[r['graph'], r['kind']].append(r); size = r
mid = lambda n, k: st.median(next_step.level(r['loads']) if r['loads'] else 99 for r in got[n, k])
for n in names: print(f"{n[:36]:36} {got[n, kinds[0]][0]['size']:3}", *(f'{mid(n, k):6.2f}' for k in kinds), '| s', *(f"{st.median(r['seconds'] for r in got[n, k]):5.1f}" for k in kinds))
for k in kinds[1:]:
    d = [mid(n, k) - mid(n, kinds[0]) for n in names]; print(f"{k}: {st.mean(d):+.2f} +- {st.stdev(d) / math.sqrt(len(d)):.2f}, lighter {sum(x < -.01 for x in d)}, heavier {sum(x > .01 for x in d)}; time {st.mean(st.median(r['seconds'] for r in got[n, k]) / st.median(r['seconds'] for r in got[n, kinds[0]]) for n in names):.2f} times")
