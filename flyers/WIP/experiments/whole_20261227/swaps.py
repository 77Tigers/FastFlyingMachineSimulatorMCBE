"""All graphs that differ from a flyer in who makes one move (or, PAIRS, two moves) of its core, each built from the blocks of the flyer with heat: swaps.py MOVES/CYCLE FLYER OUT STEPS HEAT JOBS [PAIRS]
Core: the heaviest segments and their partners. PAIRS: so many random pairs of changes, instead of the single ones. Log OUT/log.jsonl, all flyers stay that are light."""
import collections, itertools, json, os, random, sys, threading, time; from concurrent.futures import ThreadPoolExecutor
import evolve as E; from evolve import graphs, next_step, then
speed, flyer, out, steps, hot, jobs = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6]); pairs = int(sys.argv[7]) if len(sys.argv) > 7 else 0; os.makedirs(out, exist_ok=True)
S = graphs.Space(E.EXE, *map(int, speed.split('/'))); g, loads = graphs.look(E.EXE, flyer); words, made = S.inner(g); links = {(v, s) for (v, _), (_, s) in made.items()}
heavy = {i for i, l in enumerate(loads) if l == max(loads)}; core = heavy | {x for l in links for x in l if set(l) & heavy}
one = [((v, t), (k, s)) for (v, t), old in made.items() if v in core or old[1] in core for k in ('push', 'pull') for s in S.near(made, v, 3) - {v} if (k, s) != old and t in S.by[k][words[s], words[v]] and (v in core or s in core)]
rng = random.Random(int(time.time())); todo = [[c] for c in one] if not pairs else [rng.sample(one, 2) for _ in range(pairs)]; rng.shuffle(todo); seen = set(); lock = threading.Lock(); done = []
print('core', sorted(core), 'heavy', sorted(heavy), len(one), 'single changes,', len(todo), 'to build; now', then(loads), flush=True)
def go(j):
    n, change = j; new = dict(made); new.update(dict(change)); G = S.graph((words, new)); T = graphs.text(G)
    with lock:
        if T in seen or not graphs.whole(G): return
        seen.add(T)
    t, o = f'{out}/{n}.t', f'{out}/{n}.flyer'; open(t, 'w').write(T); began = time.time(); got = E.heat(t, flyer, steps, hot, n, o); os.remove(t)
    with lock:
        done.append((then(got) if got else (99, 99), n, change, got)); open(out + '/log.jsonl', 'a').write(json.dumps(dict(n=n, change=change, text=T, loads=got, steps=steps, heat=hot, start=flyer, seconds=time.time() - began)) + '\n')
        if got and next_step.level(got) > next_step.level(loads) + 1.3 and os.path.exists(o): os.remove(o)
with ThreadPoolExecutor(jobs) as p: list(p.map(go, enumerate(todo, len(os.listdir(out)) * 1000)))
for y, n, c, got in sorted(done, key=str)[:14]: print(round(y[0], 3), round(y[1], 3), n, ' '.join(f'{v}@{t}:{k}{s}' for (v, t), (k, s) in c), sorted(got, reverse=True) if got else '', flush=True)
