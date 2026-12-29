"""Which series of builds is best? series.py EXE OUT SEEDS JOBS PER_SPEED WAY..: every graph until the search stops by itself, WAY = `now` or FIRST,GROWTH,ON (EXE built with slow.patch: the size of the first build, how much larger the next ones are, 1 if every second one goes on from the best). Graphs: the PER_SPEED lightest of the bank per speed, and the timings of builder_speed_20261219/targets.txt. Shows against the first WAY, per graph the middle over the seeds: the level at the end, the seconds, and the level that was there after so many seconds. Lines go to OUT/log.jsonl."""
import collections, concurrent.futures, glob, json, math, os, statistics as st, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, out, seeds, jobs, per, ways = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6:]; os.makedirs(out, exist_ok=True)
AT = (.5, 1, 2, 4, 8, 16)
def read(f):
    try: return f, *graphs.look(exe, f)
    except Exception: return None
files = {}
bank = [f for f in glob.glob(os.path.join(ROOT, 'flyers', 'bank', 'pl*', '*.flyer')) if int(os.path.basename(os.path.dirname(f))[2:]) <= 30]
with concurrent.futures.ThreadPoolExecutor(12) as pool: known = [k for k in pool.map(read, bank) if k and k[2] and len(k[2]) >= 5]
count, seen = collections.Counter(), set()
for f, g, l in sorted(known, key=lambda k: next_step.level(k[2])):
    speed = round(10 * g[0][0].count('1') / len(g[0][0]), 2); key = speed, len(g[0]), tuple(sorted(g[1].values())), tuple(sorted(l))
    if count[speed] < per and key not in seen:
        seen.add(key); count[speed] += 1; name = os.path.relpath(f, os.path.join(ROOT, 'flyers', 'bank'))[:-6].replace(os.sep, '_'); files[name] = f'{out}/{name}.t'
        with open(files[name], 'w') as t: t.write(graphs.text(g))
at = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(ROOT, 'flyers', 'WIP', 'experiments', '**', 'timings', '**', '*.txt'), recursive=True)}
for line in open(os.path.join(ROOT, 'flyers', 'WIP', 'experiments', 'builder_speed_20261219', 'targets.txt')):
    name = line.split()[0]
    if name in at: files[name] = at[name]
    else: print('no timing file for', name)
print(len(files), 'graphs', flush=True)
first = int(os.environ.get('FIRST_SEED', 1))
large = os.environ.get('LARGE')  # only graphs of 10 segments or more
if large: files = {n: f for n, f in files.items() if sum(l.startswith('word') for l in open(f)) >= 10}
def one(job):
    name, seed, way = job; env = dict(os.environ, TRACE='1'); env.pop('SERIES', None)
    if way != 'now': env['SERIES'] = way
    path = f'{out}/{name}_{ways.index(way)}_{seed}.flyer'
    run = subprocess.run([exe, 'build', '--timing', files[name], '--seed', str(seed), '-o', path], capture_output=True, text=True, env=env)
    if os.path.exists(path): os.remove(path)
    trace = [(float(l[1]), int(l[2]), list(map(int, l[3:]))) for l in map(str.split, run.stderr.splitlines()) if l and l[0] == 'trace']
    curve, best = [], 99
    for t, _, l in trace:
        y = next_step.level(l)
        if y < best: best = y; curve.append((t, y))
    return dict(graph=name, seed=seed, way=way, curve=curve, seconds=max((t for t, _, _ in trace), default=None), steps=max((d for _, d, _ in trace), default=None), loads=graphs.loads_in(run.stdout))
rows = collections.defaultdict(list)
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as log:
    for r in pool.map(one, [(n, s, w) for s in range(first, first + seeds) for n in files for w in ways]):
        log.write(json.dumps(r) + '\n'); log.flush()
        if r['curve']: rows[r['graph'], r['way']].append(r)
def compare(way, of):
    d = [st.median(map(of, rows[n, way])) - st.median(map(of, rows[n, ways[0]])) for n in files if rows[n, way] and rows[n, ways[0]]]
    return f'{st.mean(d):+.3f} +- {st.stdev(d) / math.sqrt(len(d)):.3f} ({sum(x < -.01 for x in d)} lighter, {sum(x > .01 for x in d)} heavier)'
there = lambda t: lambda r: min([y for s, y in r['curve'] if s <= t], default=r['curve'][0][1])
for way in ways:
    s = [st.median(r['seconds'] for r in rows[n, way]) for n in files if rows[n, way]]
    print(way, '| seconds until it stops: middle', round(st.median(s), 1), 'all', round(sum(s)))
    if way != ways[0]:
        print('   at the end', compare(way, lambda r: r['curve'][-1][1]))
        for t in AT: print(f'   after {t} s', compare(way, there(t)))
for n in files: print(f'{n[:40]:40}', *(f"{st.median(r['curve'][-1][1] for r in rows[n, w]):6.2f} {st.median(r['seconds'] for r in rows[n, w]):5.1f}s |" if rows[n, w] else 'none |' for w in ways))
