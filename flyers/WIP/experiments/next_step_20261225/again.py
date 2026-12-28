"""Why don't big changes help? Finished flyers of one graph, a part made anew, and what comes out: again.py GRAPH.t FOLDER STARTS STEPS TRIES CONFIG..    (NOTES.md, "Why don't big changes help?")
CONFIG is k,hot,after,where[,set]: k neighbouring segments out and in again, heat from `hot` to 0 during `after` placements, where = all | local | frozen; set as 1-2-3.
The starts are lone builds of STEPS placements, then 4,000 without heat. Every try goes to FOLDER/again.jsonl, one that is there already is not made twice."""
import json, os, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(R, 'tools')); exe = os.path.join(R, 'target', 'release', 'gc-anew2.exe')
weight = lambda loads: float(np.log(sum(1.6 ** l for l in loads)) / np.log(1.6)); level = lambda loads: max(loads) - 1 / loads.count(max(loads))
def run(file, *more, env={}): return subprocess.run([exe, 'build', '--timing', file, '--builders', '1', *map(str, more)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'ALIKE': '1', **{k: str(v) for k, v in env.items()}}).stdout
def tries(said): return [dict(steps=int(m[3]), end=None if m[4] == '-' else [int(x) for x in m[7].split(',')], set=[int(x) for x in m[6].split(',') if x]) for m in re.finditer(r'^ANEW (\d+) (\d+) (\d+) (\S+) (\S+) (\S*) (\S+)$', said, re.M)]
def start(file, folder, seed, steps):
    keep = f'{folder}/s{seed}.json'
    if not os.path.exists(keep):
        run(file, '--steps', steps, '--seed', seed, '-o', f'{folder}/raw{seed}.flyer')
        got = tries(run(file, '--steps', 1, '--seed', 1, '--from', f'{folder}/raw{seed}.flyer', '-o', f'{folder}/s{seed}.flyer', env=dict(ANEW=0, AFTER=4000))) if os.path.exists(f'{folder}/raw{seed}.flyer') else []
        json.dump(got[0]['end'] if got else None, open(keep, 'w'))
    return json.load(open(keep))
def rows(folder): return [json.loads(l) for l in open(f'{folder}/again.jsonl')] if os.path.exists(f'{folder}/again.jsonl') else []
def main():
    file, folder, (starts, steps, count), configs = sys.argv[1], sys.argv[2], map(int, sys.argv[3:6]), sys.argv[6:]; os.makedirs(folder, exist_ok=True); lock = threading.Lock(); threads = int(os.environ.get('THREADS', 14))
    with ThreadPoolExecutor(threads) as pool: made = {s: l for s, l in zip(range(1, starts + 1), pool.map(lambda s: start(file, folder, s, steps), range(1, starts + 1))) if l}
    done = {(r['config'], r['start'], r['n']) for r in rows(folder)}; jobs = [(c, s, n) for c in configs for s in made for n in range(count) if (c, s, n) not in done]
    def one(job):
        c, s, n = job; k, hot, after, where, *set_ = c.split(','); env = dict(ANEW=k, HOT=hot, AFTER=after, WHERE=where, GROW=1); 
        if set_: env['SET'] = set_[0].replace('-', ',')
        # Until it is whole: a part that does not go back in is no try, but its placements count.
        got = tries(run(file, '--steps', 1, '--seed', 5000 + n, '--from', f'{folder}/s{s}.flyer', env=env)); 
        with lock, open(f'{folder}/again.jsonl', 'a') as f: f.write(json.dumps(dict(config=c, start=s, n=n, begin=made[s], tries=got)) + '\n')
    with ThreadPoolExecutor(threads) as pool: list(pool.map(one, jobs))
    show(folder, configs)
def table(folder, config, by=weight):
    pairs = [(r['start'], by(r['begin']), by(t['end'])) for r in rows(folder) if r['config'] == config for t in r['tries'][-1:] if t['end']]
    lost = sum(1 for r in rows(folder) if r['config'] == config and not (r['tries'] and r['tries'][-1]['end'])); return pairs, lost
def slope(pairs):
    """Memory, and its error from leaving out one start at a time."""
    ids = sorted({p[0] for p in pairs}); x = np.array([np.mean([p[1] for p in pairs if p[0] == i]) for i in ids]); y = np.array([np.mean([p[2] for p in pairs if p[0] == i]) for i in ids])
    f = lambda m: np.polyfit(x[m], y[m], 1)[0]; every = np.ones(len(x), bool); jack = [f(np.arange(len(x)) != i) for i in range(len(x))]
    d = y - x; return f(every), np.sqrt((len(x) - 1) * np.var(jack)), d.mean(), d.std(ddof=1) / len(d) ** .5, y.mean(), y.std()
def show(folder, configs):
    one = {r['start']: weight(r['begin']) for r in rows(folder)}; print(folder, len(one), 'starts, weight', f'{np.mean(list(one.values())):.2f}, spread {np.std(list(one.values())):.2f}, {min(one.values()):.2f} to {max(one.values()):.2f}')
    print(f'{"k,hot,after,where":26} memory          gain            end    lightest tenth  lost')
    for c in configs:
        p, lost = table(folder, c)
        if len(p) > 2: m = slope(p); print(f'{c:26} {m[0]:+.2f} +- {m[1]:.2f}  {m[2]:+.2f} +- {m[3]:.2f}  {m[4]:.2f}  {np.quantile([q[2] for q in p], .1):.2f}  {lost}')
if __name__ == '__main__': main()
