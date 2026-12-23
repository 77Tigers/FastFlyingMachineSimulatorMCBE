"""Long builds from scratch: the pressure gets time to work. Every graph by turns, with another seed each time.
long.py EXE OUT SECONDS STEPS FLYER...   (its graph, not its blocks; or a timing, .t)"""
import concurrent.futures, itertools, os, random, re, subprocess, sys, threading, time
exe, out, end, steps, files = sys.argv[1], sys.argv[2], time.time() + float(sys.argv[3]), sys.argv[4], list(dict.fromkeys(sys.argv[5:]))   # twice the same would give the same builds twice
os.makedirs(out, exist_ok=True)
graphs = []
for i, f in enumerate(files):
    o = open(f).read() if f.endswith('.t') else subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout
    graphs.append(f'{out}/graph{i}.t'); open(graphs[-1], 'w').write(''.join(l + '\n' for l in o.split('\n') if l and not l.startswith('loads')))
seed, lock = random.randrange(10 ** 6), threading.Lock()
jobs = ((g, seed + k) for k in itertools.count() for g in graphs)
def worker():
    while time.time() < end:
        with lock: g, s = next(jobs)
        name = f'{g[:-2]}_{s}.flyer'
        o = subprocess.run([exe, 'build', '--timing', g, '--seed', str(s), '--steps', steps, '-o', name], capture_output=True, text=True).stdout
        got = re.search(r'loads \[(.*?)\], (flies \(0)?', o)
        if got:
            loads = sorted(map(int, got[1].split(',')), reverse=True)
            print(loads[0], 'x', loads.count(loads[0]), f'mean {sum(loads) / len(loads):.2f}', 'flies' if got[2] else 'DOES NOT FLY', name, flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for f in [pool.submit(worker) for _ in range(2)]: f.result()
