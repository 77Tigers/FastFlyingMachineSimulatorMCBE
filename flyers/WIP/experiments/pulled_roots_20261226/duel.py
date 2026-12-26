"""Builds graphs with the same steps and seeds, to compare them: duel.py EXE STEPS SEEDS JOBS OUT.jsonl FLYER|FILE.t|LOG.jsonl:NUMBER..   LOG:3 are the graphs of the three lightest flyers of a log. The work per segment is the same for all."""
import json, os, statistics as st, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools')); import graphs, next_step
exe = os.path.abspath(sys.argv[1]); steps, seeds, jobs = map(int, sys.argv[2:5]); out = sys.argv[5]; os.makedirs(out + '_flyers', exist_ok=True); todo, got, lock = {}, {}, threading.Lock()
for a in sys.argv[6:]:
    if '.jsonl' in a:
        log, n = a.rsplit(':', 1); rows = sorted((r for r in graphs.rows_of(log) if r['loads'] and 'best known' not in r['name']), key=lambda r: next_step.level(r['loads'])); seen = list(dict.fromkeys(r['text'] for r in rows))[:int(n)]
        for t in seen: todo[next(r['name'] for r in rows if r['text'] == t)] = graphs.parse(t)
    else: todo[os.path.basename(a)] = graphs.parse(open(a).read()) if a.endswith('.t') else graphs.read(exe, a)
def one(job):
    seed, name = job; g = todo[name]; path = os.path.join(out + '_flyers', f'{list(todo).index(name)}_{steps}_{seed}_{os.getpid()}'); l = graphs.build(exe, g, steps, seed, path)
    with lock: got.setdefault(name, []).append((next_step.level(l) if l else 99, l, path)); open(out, 'a').write(json.dumps(dict(name=name, moves=g[0][0].count('1'), cycle=len(g[0][0]), steps=steps, seed=seed, loads=l, text=graphs.text(g), flyer=os.path.basename(path) + '.flyer')) + '\n')
with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(s, n) for s in range(1, seeds + 1) for n in todo]))
for name in sorted(got, key=lambda n: st.median(x[0] for x in got[n])): g = sorted(got[name], key=lambda x: x[0]); print(f'{len(todo[name][0]):2} segments, middle {st.median(x[0] for x in g):.2f}:', *(f'{x[0]:.2f}' for x in g), '|', name, '| PL', max(g[0][1] or [99]), *sorted(g[0][1] or [], reverse=True), g[0][2] + '.flyer')
