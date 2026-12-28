"""Between timings with the same push limit: the one that pulls the flyer apart the least, or as before? timing.py OLD.exe NEW.exe OUT.jsonl GRAPHS STEPS SEEDS JOBS: graphs of all speeds from the database; where the two choose another timing both are built with the same seeds."""
import json, os, random, re, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor; import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import builds, next_step, graphs
exe, out, many, steps, seeds, jobs = sys.argv[1:3], sys.argv[3], *map(int, sys.argv[4:8]); rng = random.Random(int(os.environ.get("SEED", 7))); B = builds.Builds(); todo = []
for speed, in B.db.execute('select distinct speed from graphs').fetchall():
    rows = B.db.execute("select distinct moves, cycle, segments, arrows from graphs join builds on graphs.id = graph where speed = ? and words != '' and segments <= 24", (speed,)).fetchall(); todo += rng.sample(rows, min(many, len(rows)))
def ask(e, g): 
    try: return json.loads(subprocess.run([e, 'estimate'], input=g, capture_output=True, text=True, timeout=60).stdout)
    except Exception: return None
def go(r):
    m, c, n, a = r; g = f'graph {n} {int(m)} {c}\n' + ''.join(f'arrow {v} {k} {s} {int(x)}\n' for v, k, s, x in json.loads(a)); t = []; said = []
    for e in exe: b = time.time(); said.append(ask(e, g)); t.append(time.time() - b)
    row = dict(speed=round(10 * m / c, 2), segments=n, seconds=t, pl=[s and s['pl'] for s in said], strain=[], built=[])
    if all(said) and all('text' in s['timing'] for s in said):
        if said[0]['timing']['words'] != said[1]['timing']['words'] or said[0]['strain'] != said[1]['strain']:
            for s in said:
                row['strain'].append(sum(s['strain'])); got = []
                for seed in range(seeds): p = f'{out}.{os.getpid()}.{id(row)}.{seed}'; l = graphs.build(exe[0], graphs.parse(s['timing']['text']), steps, seed, p, 1); got.append(next_step.level(l) if l else None); os.path.exists(p + '.flyer') and os.remove(p + '.flyer')
                row['built'].append(got)
    return row
with ThreadPoolExecutor(jobs) as p, open(out, 'w') as f: R = [r for r in p.map(go, todo) if f.write(json.dumps(r) + '\n')]
print(len(R), 'graphs, PL said higher', sum(1 for r in R if None not in r['pl'] and r['pl'][1] > r['pl'][0]), 'lower', sum(1 for r in R if None not in r['pl'] and r['pl'][1] < r['pl'][0]), 'seconds', np.sum([r['seconds'] for r in R], 0).round(1))
D = [r for r in R if r['built']]; ok = [r for r in D if all(x is not None for b in r['built'] for x in b)]; print(len(D), 'with another timing,', len(ok), 'always built; never built old/new', [sum(all(x is None for x in r['built'][i]) for r in D) for i in (0, 1)])
d = np.array([np.mean(r['built'][1]) - np.mean(r['built'][0]) for r in ok]); s = np.array([r['strain'][1] - r['strain'][0] for r in ok])
if len(d) > 2: print(f'new - old: level {d.mean():+.3f} +- {d.std() / len(d) ** .5:.3f}, lightest {np.mean([min(r["built"][1]) - min(r["built"][0]) for r in ok]):+.3f}; strain {s.mean():+.1f}'); print('by speed', {v: (round(float(np.mean(d[[r['speed'] == v for r in ok]])), 2), sum(r['speed'] == v for r in ok)) for v in sorted({r['speed'] for r in ok})})
