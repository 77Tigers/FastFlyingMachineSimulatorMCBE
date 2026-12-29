"""How often does the builder get a flyer back from its graph alone? rebuild.py EXE OUT PER_SPEED PARTS SEEDS JOBS KIND..: of every speed the PER_SPEED lightest flyers of the bank (another graph each, 5 segments or more), built from nothing by 8 builders with PARTS times the usual steps. KIND: `no`, or a floor as in floor.py. Lines go to OUT/log.jsonl; per kind how often the PL of the bank flyer came back, and per graph the difference of the middle levels to the first kind."""
import collections, concurrent.futures, glob, json, math, os, statistics, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, out, per, part, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); kinds = sys.argv[7:]
os.makedirs(out, exist_ok=True)
name = lambda f: os.path.relpath(f, os.path.join(ROOT, 'flyers', 'bank')).replace(os.sep, '/')
def read(f):
    try: return f, *graphs.look(exe, f)
    except Exception: return None
pls = [f for f in glob.glob(os.path.join(ROOT, 'flyers', 'bank', 'pl*', '*.flyer')) if int(os.path.basename(os.path.dirname(f))[2:]) <= 30]
with concurrent.futures.ThreadPoolExecutor(12) as pool: known = [k for k in pool.map(read, pls) if k and k[2] and len(k[2]) >= 5]
chosen, seen, count = [], set(), collections.Counter()
for f, g, l in sorted(known, key=lambda k: next_step.level(k[2])):
    speed = round(10 * g[0][0].count('1') / len(g[0][0]), 2); key = speed, len(g[0]), tuple(sorted(g[1].values())), tuple(sorted(l))
    if count[speed] < per and key not in seen: seen.add(key); count[speed] += 1; chosen.append((f, g, l, speed))
print(len(known), 'flyers read,', len(chosen), 'chosen; speeds', dict(count), flush=True)
def one(job):
    (f, g, l, speed), seed, kind = job; path = f'{out}/{name(f)[:-6].replace('/', '_')}_{kind.replace(",", "_")}_{seed}'; env = dict(os.environ); env.pop('FLOOR', None); env.pop('FLOOR_AT', None)
    if kind != 'no': env['FLOOR'] = kind
    with open(path + '.t', 'w') as t: t.write(graphs.text(g))
    steps = 4_000_000 / (40 + sum(w.count('1') for w in g[0]))
    try: said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(int(part * steps)), '--seed', str(seed), '-o', path + '.flyer'], capture_output=True, text=True, env=env, timeout=60).stdout
    except subprocess.TimeoutExpired: said = ''
    for end in ('.t', '.flyer'):
        if os.path.exists(path + end): os.remove(path + end)
    return dict(flyer=name(f), speed=speed, size=len(l), known=l, kind=kind, seed=seed, part=part, loads=graphs.loads_in(said) if '(0 problems)' in said else None, text=graphs.text(g))
rows = collections.defaultdict(dict)
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as log:
    for r in pool.map(one, [(c, s, k) for s in range(seeds) for c in chosen for k in kinds]): log.write(json.dumps(r) + '\n'); log.flush(); rows[r['flyer'], r['kind']][r['seed']] = r
level = lambda r: next_step.level(r['loads']) if r['loads'] else 99
for k in kinds:
    all = [r for c in chosen for r in rows[name(c[0]), k].values()]
    back = [sum(r['loads'] is not None and max(r['loads']) <= max(c[2]) for r in rows[name(c[0]), k].values()) for c in chosen]
    print(f'{k}: the PL of the bank came back in {sum(back)} of {len(all)} builds, for {sum(b > 0 for b in back)} of {len(chosen)} graphs; nothing built {sum(r["loads"] is None for r in all)}')
for k in kinds[1:]:
    d = [statistics.median(map(level, rows[name(c[0]), k].values())) - statistics.median(map(level, rows[name(c[0]), kinds[0]].values())) for c in chosen]
    m = statistics.mean(d); print(f'{k} against {kinds[0]}: level {m:+.3f} +- {statistics.stdev(d) / math.sqrt(len(d)):.3f} over the graphs, lighter {sum(x < -.01 for x in d)}, heavier {sum(x > .01 for x in d)}')
print('graph, segments, bank | per kind: how often back, middle level')
for f, g, l, speed in chosen: print(f'{speed:5} {name(f)[:46]:46} {len(l):3} {next_step.level(l):6.2f} |', *(f"{sum(r['loads'] is not None and max(r['loads']) <= max(l) for r in rows[name(f), k].values())}/{seeds} {statistics.median(map(level, rows[name(f), k].values())):.2f} " for k in kinds))
