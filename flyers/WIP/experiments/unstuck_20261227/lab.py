"""Runs `graph-construct lab` (one builder, one flyer; tools/src/construct/build/lab.rs of the test builder) many times and keeps every answer in out/NAME.jsonl; what is there already is not run again.
The graphs and their flyers come from next_step_20261225 (lone builds, then 4,000 placements without heat): core = the loops of an N4 graph, n3, n4."""
import itertools, json, os, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); R = os.path.join(HERE, *4 * ['..']); EXE = os.path.join(R, 'target', 'release', 'gc-lab.exe')
OLD = os.path.join(HERE, '..', 'next_step_20261225', 'out')
GRAPHS = dict(core=('shrink4/9.t', 'again_core', 24), n3=('n3_13.t', 'again_n3', 24), n4=('n4.t', 'again_n4', 16))
timing = lambda g: os.path.join(OLD, GRAPHS[g][0]); flyer = lambda g, s: os.path.join(OLD, GRAPHS[g][1], f's{s}.flyer')
starts = lambda g: [s for s in range(1, GRAPHS[g][2] + 1) if os.path.exists(flyer(g, s))]
weight = lambda loads: float(np.log(sum(1.6 ** l for l in loads)) / np.log(1.6)); level = lambda loads: max(loads) - 1 / loads.count(max(loads))
def arrows(g):
    """Victim, source, moves of every arrow, and the number of segments."""
    lines = open(timing(g)).read().split('\n'); return [(int(w[1]), int(w[3]), int(w[4]) if len(w) > 4 else 1) for l in lines if (w := l.split())[:1] == ['arrow']], sum(l.startswith('word') for l in lines)
def rows(name): p = f'{OUT}/{name}.jsonl'; return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def run(name, jobs, threads=14, slim=lambda r: r):
    """jobs: (key, graph, start file, list of options). The answers with their keys, in all."""
    path = f'{OUT}/{name}.jsonl'; done = {json.dumps(r['key']) for r in rows(name)}; lock = threading.Lock()
    def one(job):
        key, g, start, options = job; said = subprocess.run([EXE, 'lab', timing(g) if g in GRAPHS else g, start, *map(str, options)], capture_output=True, text=True).stdout.strip().split('\n')[-1]
        r = json.loads(said) if said.startswith('{') else None; r = dict(key=key, **slim(r)) if r else dict(key=key, failed=True)
        if not r and said != 'null': return  # it was stopped: that is no answer
        with lock, open(path, 'a') as f: f.write(json.dumps(r) + '\n')
    todo = [j for j in jobs if json.dumps(j[0]) not in done]
    with ThreadPoolExecutor(threads) as pool: list(pool.map(one, todo))
    want = {json.dumps(j[0]) for j in jobs}; return [r for r in rows(name) if json.dumps(r['key']) in want]
def err(v): v = np.asarray(v, float); return v.mean(), v.std(ddof=1) / len(v) ** .5
def per_start(pairs):
    """Mean and error with one number per flyer, as tries from one flyer are not independent. pairs: (start, value)."""
    d = {}; [d.setdefault(s, []).append(v) for s, v in pairs]; return err([np.mean(v) for v in d.values()])
def moved(a, b):
    """How far every segment went, in blocks, when the whole flyer going somewhere does not count (the middle one of the segments stays)."""
    d = np.array(b['middle']) - np.array(a['middle']); return d - np.median(d, axis=0)
