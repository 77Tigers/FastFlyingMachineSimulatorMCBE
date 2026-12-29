"""One build with as many steps as the series took: same_steps.py EXE SERIES_OUT JOBS [SLOW..]: for every run `now` in the log of series.py the same graph and seed, in one build. SLOW: more kinds of that one build, with the floor of slow.patch (HIGH,END,LOW); `time`: one build with as many steps as fit into the seconds of the series, by the seconds of an earlier run of this. Lines go to SERIES_OUT/same.jsonl."""
import collections, concurrent.futures, glob, json, math, os, statistics as st, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, out, jobs, kinds = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4:] if 'time' in sys.argv else ['one', *sys.argv[4:]]
at = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(ROOT, 'flyers', 'WIP', 'experiments', '**', 'timings', '**', '*.txt'), recursive=True)} | {os.path.basename(p)[:-2]: p for p in glob.glob(f'{out}/*.t')}
now = [r for r in graphs.rows_of(f'{out}/log.jsonl') if r['way'] == 'now' and r['curve'] and r['steps']]
before = collections.defaultdict(list)
for r in graphs.rows_of(f'{out}/same.jsonl'):
    if r['kind'] == 'one': before[r['graph']].append(r['series_seconds'] / r['seconds'])
def one(job):
    r, kind = job; env = dict(os.environ); env.pop('SLOW', None); path = f"{out}/same_{r['graph']}_{r['seed']}_{kinds.index(kind)}.flyer"
    if kind not in ('one', 'time'): env['SLOW'] = kind
    steps = int(r['steps'] * st.median(before[r['graph']])) if kind == 'time' else r['steps']
    began = time.time(); said = subprocess.run([exe, 'build', '--timing', at[r['graph']], '--steps', str(steps), '--seed', str(r['seed']), '-o', path], capture_output=True, text=True, env=env).stdout
    if os.path.exists(path): os.remove(path)
    return dict(graph=r['graph'], seed=r['seed'], kind=kind, steps=steps, loads=graphs.loads_in(said) if '(0 problems)' in said else None, seconds=round(time.time() - began, 2), series=r['curve'][-1][1], series_seconds=r['seconds'])
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/same.jsonl', 'a') as log:
    rows = []
    for r in pool.map(one, [(r, k) for r in now for k in kinds]): rows.append(r); log.write(json.dumps(r) + '\n'); log.flush()
level = lambda r: next_step.level(r['loads']) if r['loads'] else 99
def compare(name, a, b):
    d = {g: st.median(a[g]) - st.median(b[g]) for g in a if a[g] and b[g] and max(a[g]) < 99}
    for part, some in (('all', d), ('10 segments or more', {g: x for g, x in d.items() if size[g] >= 10}), ('fewer', {g: x for g, x in d.items() if size[g] < 10})):
        x = list(some.values()); print(f'{name}, {part}: {st.mean(x):+.3f} +- {st.stdev(x) / math.sqrt(len(x)):.3f} over {len(x)} graphs, lighter {sum(v < -.01 for v in x)}, heavier {sum(v > .01 for v in x)}')
    return d
size = {r['graph']: sum(l.startswith('word') for l in open(at[r['graph']])) for r in now}
by = {k: collections.defaultdict(list) for k in kinds}; series = collections.defaultdict(list)
for r in rows: by[r['kind']][r['graph']].append(level(r))
for r in now: series[r['graph']].append(r['curve'][-1][1])
print('seconds: series', round(sum(r['seconds'] for r in now)), *(f"{k} {sum(r['seconds'] for r in rows if r['kind'] == k):.0f}" for k in kinds), '| nothing built', sum(not r['loads'] for r in rows))
d = compare(f'{kinds[0]}: one build against the series', by[kinds[0]], series)
for k in kinds[1:]: compare(f'floor {k} against one build', by[k], by['one'])
for g in d: print(f'{g[:40]:40} {size[g]:3} series {st.median(series[g]):6.2f}', *(f'{k} {st.median(by[k][g]):6.2f}' for k in kinds))
