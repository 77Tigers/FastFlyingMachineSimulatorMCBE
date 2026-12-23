"""The same comparison for the explorer: every score goes on from the same flyers with the same seeds for so many seconds.
bench_explore.py EXE GRAPHS OUT.jsonl FROM-TO SECONDS SCORE...   (starts are built once, in GRAPHS/start). Table: bench.py OUT.jsonl"""
import concurrent.futures, glob, json, os, re, subprocess, sys, threading
from bench import table
exe, graphs, out, seeds, seconds, *scores = sys.argv[1:]
os.makedirs(graphs + '/start', exist_ok=True)
names, lock = [os.path.basename(g)[:-4] for g in sorted(glob.glob(graphs + '/*.txt'))], threading.Lock()
def start(g):
    f = f'{graphs}/start/{g}.flyer'
    if not os.path.exists(f): subprocess.run([exe, 'build', '--timing', f'{graphs}/{g}.txt', '--seed', '50', '--steps', '4000', '-o', f], capture_output=True)
def run(job):
    seed, g, score = job; name = f'{out}.{threading.get_ident()}.flyer'
    subprocess.run([exe, 'explore', f'{graphs}/start/{g}.flyer', seconds, str(seed), name], capture_output=True, env=os.environ | {'SCORE': '' if score == 'base' else score})
    got = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'timing', name], capture_output=True, text=True).stdout) if os.path.exists(name) else None
    if got: os.remove(name)
    with lock, open(out, 'a') as f: print(json.dumps(dict(score=score, graph=g, seed=seed, loads=[int(l) for l in got[1].split(',')] if got else None)), file=f)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    list(pool.map(start, names)); list(pool.map(run, [(k, g, s) for k in range(*map(int, seeds.split('-'))) for g in names for s in scores]))
table(out)
