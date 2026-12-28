"""Short builds of timing files, the lightest first: thin_build.py STEPS SEEDS JOBS LOG FILE.t..  A line per build in LOG (jsonl), flyers beside the timing files."""
import json, os, sys, threading, time; from concurrent.futures import ThreadPoolExecutor
from thin import graphs, EXE; from evolve import then
steps, seeds, jobs, log = *map(int, sys.argv[1:4]), sys.argv[4]; lock = threading.Lock(); got = []
def one(j):
    f, s = j; g = graphs.parse(open(f).read()); began = time.time(); path = f'{f[:-2]}_{steps}_{s}'
    try: loads = graphs.build(EXE, g, steps, s, path, 1)
    except Exception as e: loads = None
    with lock: open(log, 'a').write(json.dumps(dict(n=os.path.basename(path), text=graphs.text(g), loads=loads, steps=steps, seed=s, flyer=path + '.flyer' if loads else None, seconds=time.time() - began)) + '\n')
    return ((then(loads) if loads else (99, 99)), f, s, loads)
with ThreadPoolExecutor(jobs) as p: got = list(p.map(one, [(f, s) for f in sys.argv[5:] for s in range(1, seeds + 1)]))
for f in sorted(sys.argv[5:], key=lambda f: min(x[0] for x in got if x[1] == f)): print(f, [round(x[0][0], 1) for x in got if x[1] == f], (lambda l: sorted(l, reverse=True) if l else None)(min((x for x in got if x[1] == f), key=lambda x: x[0])[3]), flush=True)
