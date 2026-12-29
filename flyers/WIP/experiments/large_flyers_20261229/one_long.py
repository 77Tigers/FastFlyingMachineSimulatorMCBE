"""One long build or a series of short ones? one_long.py EXE SEEDS JOBS TIMES FILE.t..: the search that `graph-construct build` does without --steps (as the page: new, go on, new, go on, every pair twice as long, until 3 times what the lowest PL took), against single builds of TIMES (0.5,1,2,4) the usual steps, all with 8 builders. Shows the PLs and the seconds. Lines go to out/one_long.jsonl."""
import collections, concurrent.futures, json, os, statistics, subprocess, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, seeds, jobs, times = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(','); here = os.path.dirname(os.path.abspath(__file__))
def one(job):
    f, how, seed = job; words = [l.split()[1] for l in open(f) if l.startswith('word')]; usual = 4_000_000 // (40 + sum(w.count('1') for w in words))
    out = f'{here}/out/one_{os.path.basename(f)}_{how}_{seed}.flyer'; began = time.time()
    said = subprocess.run([exe, 'build', '--timing', f, '--seed', str(seed), '-o', out, *([] if how == 'series' else ['--steps', str(int(float(how) * usual))])], capture_output=True, text=True).stdout
    if os.path.exists(out): os.remove(out)
    return dict(file=os.path.basename(f), how=how, seed=seed, loads=graphs.loads_in(said) if '(0 problems)' in said else None, seconds=round(time.time() - began, 2))
rows = collections.defaultdict(list)
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{here}/out/one_long.jsonl', 'a') as log:
    for r in pool.map(one, [(f, h, s) for s in range(seeds) for f in sys.argv[5:] for h in ['series', *times]]): rows[r['file'], r['how']].append(r); log.write(json.dumps(r) + '\n'); log.flush()
for (f, how), all in sorted(rows.items(), key=lambda r: r[0][0]):
    y = [r['loads'] for r in all if r['loads']]; pl = collections.Counter(map(max, y))
    print(f'{f[:28]:28} {how:6} {statistics.median(r["seconds"] for r in all):6.1f} s, level {statistics.median(map(next_step.level, y)):.2f}, PL', dict(sorted(pl.items())))
