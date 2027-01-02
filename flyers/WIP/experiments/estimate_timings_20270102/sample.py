"""Real builds of random graphs at every sort of timing, all with the same effort: sample.py EXE OUT SECONDS JOBS TIMING..   TIMING: NAME=MOVES/CYCLE[:RHYTHM,RHYTHM], or --again LOG
Graphs are drawn as `breed.py` draws new designs, of 4 to 12 segments, and built whatever the estimate says of them, or its faults would not show. In turn, a graph per timing, until the time is over. OUT/log.jsonl has one line per build, with the estimate of the exe."""
import json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
exe, out, seconds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), int(sys.argv[4]); os.makedirs(out + '/flyers', exist_ok=True); end = time.time() + seconds; log = open(out + '/log.jsonl', 'a'); lock = threading.Lock()
def space(spec):
    name, rest = spec.split('='); speed, _, rhythms = rest.partition(':'); m, c = map(int, speed.split('/')); t = time.time()
    try: S = graphs.Space(exe, m, c, rhythms=rhythms.split(',') if rhythms else ())
    except Exception as e: print(name, 'no space', str(e)[:80], flush=True); return None
    print(f'{name}: {len(S.words)} words, {time.time() - t:.0f} s', flush=True); return name, S
again = [json.loads(line) for line in open(sys.argv[6])] if sys.argv[5] == '--again' else None  # builds the graphs of a log once more, with other seeds: how much of a level is luck?
if again: random.Random(5).shuffle(again); sys.argv[5:] = []
with ThreadPoolExecutor(4) as pool: spaces = [s for s in pool.map(space, sys.argv[5:]) if s and s[1].words]
turn = 0
def one(name, moves, cycle, g, rng, steps=None):
    said = graphs.estimate(exe, g); pistons = sum(w.count('1') for w in g[0]); steps = steps or int(1_200_000 / (40 + pistons)); seed = rng.randrange(10 ** 6); path = f'{out}/flyers/{seed}'; t = time.time()
    try: loads = graphs.build(exe, g, steps, seed, path, builders=1, seconds=150)
    except Exception: loads = None
    row = dict(name=name, moves=moves, cycle=cycle, size=len(g[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - t, 1), burden=said and said['burden'], guess=said and said['loads'], text=graphs.text(g))
    with lock: log.write(json.dumps(row) + '\n'); log.flush()
def work(k):
    global turn
    rng = random.Random(f'{out} {k} {time.time()}')
    while time.time() < end:
        if again:
            with lock: old = again.pop() if again else None
            if not old: return
            one(old['name'], old['moves'], old['cycle'], graphs.parse(old['text']), rng, old['steps']); continue
        with lock: name, S = spaces[turn % len(spaces)]; turn += 1
        g = None
        for _ in range(300):
            d = S.design(rng.randint(4, 12), rng)
            if d and graphs.whole(S.graph(d[0])): g = S.graph(d[0]); break
        if not g: continue
        one(name, S.m, S.cycle, g, rng)
with ThreadPoolExecutor(jobs) as pool: list(pool.map(work, range(jobs)))
