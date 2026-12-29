"""What does the best of 8 bring? eight.py EXE TIMINGS_OUT REPS NAME..: the usual steps S for a graph (OUT/NAME.t of series.py), spent in three ways: `swap` 8 builders that replace the worse half by the better after every round (as it is), `apart` 8 builds of one builder with S/8 each and the lightest of them, `one` a single builder with all of S. Lines go to TIMINGS_OUT/eight.jsonl."""
import collections, concurrent.futures, json, math, os, statistics as st, subprocess, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, out, reps, names = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4:]
usual = {n: 4_000_000 // (40 + sum(l.count('1') for l in open(f'{out}/{n}.t') if l.startswith('word'))) for n in names}
def build(job):
    n, seed, builders, steps, tag = job; path = f'{out}/eight_{n}_{tag}_{seed}.flyer'
    said = subprocess.run([exe, 'build', '--timing', f'{out}/{n}.t', '--steps', str(steps), '--seed', str(seed), '--builders', str(builders), '-o', path], capture_output=True, text=True).stdout
    if os.path.exists(path): os.remove(path)
    l = graphs.loads_in(said) if '(0 problems)' in said else None
    return n, tag, seed, next_step.level(l) if l else 99
got = collections.defaultdict(dict); began = time.time()
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for n, _, s, y in pool.map(build, [(n, 100 + r, 8, usual[n], 'swap') for r in range(reps) for n in names]): got[n, 'swap'][s - 100] = y
print('swap', round(time.time() - began), 's', flush=True); parts = collections.defaultdict(list)
with concurrent.futures.ThreadPoolExecutor(15) as pool:
    for n, tag, s, y in pool.map(build, [(n, 800 + 8 * r, 1, usual[n], 'one') for r in range(reps) for n in names] + [(n, 800 + 8 * r + k, 1, usual[n] // 8, 'apart') for r in range(reps) for n in names for k in range(8)]):
        if tag == 'one': got[n, 'one'][(s - 800) // 8] = y
        else: parts[n, (s - 800) // 8].append(y)
for (n, r), ys in parts.items(): got[n, 'apart'][r] = min(ys)
with open(f'{out}/eight.jsonl', 'a') as f:
    for (n, w), ys in got.items(): f.write(json.dumps(dict(graph=n, way=w, levels=ys, parts=[parts[n, r] for r in range(reps)] if w == 'apart' else None)) + '\n')
mid = lambda n, w: st.median(got[n, w].values())
for n in names: print(f'{n[:38]:38}', *(f'{w} {mid(n, w):6.2f}' for w in ('swap', 'apart', 'one')), '| a usual one of the 8 apart', f'{st.median(y for r in range(reps) for y in parts[n, r]):.2f}')
for w in ('apart', 'one'):
    d = [mid(n, w) - mid(n, 'swap') for n in names]; print(f'{w} against swap: {st.mean(d):+.2f} +- {st.stdev(d) / math.sqrt(len(d)):.2f}, lighter {sum(x < -.01 for x in d)}, heavier {sum(x > .01 for x in d)}')
print(round(time.time() - began), 's')
