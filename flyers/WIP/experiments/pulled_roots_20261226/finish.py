"""Builds the best graphs of a log for longer: finish.py EXE LOG MINUTES STEPS SEEDS TOP [JOBS] [FIRST]. The best are those whose builds are worth the lowest PL in the middle, a graph with one build only counts as .3 worse. Writes LOG's folder/long.jsonl and long/*.flyer, prints every flyer that is the lightest so far. FIRST: the first seed (1000), for more builds of the same graphs. LOG may be a long.jsonl itself."""
import collections, json, os, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
exe, log = os.path.abspath(sys.argv[1]), sys.argv[2]; minutes, steps, seeds, top = float(sys.argv[3]), *map(int, sys.argv[4:7]); jobs = int(sys.argv[7]) if len(sys.argv) > 7 else 6; first = int(sys.argv[8]) if len(sys.argv) > 8 else 1000; end = time.time() + 60 * minutes; out = os.path.dirname(log); os.makedirs(out + '/long', exist_ok=True)
worths = collections.defaultdict(list); [worths[r['text']].append(screen.worth(r['loads']) if r['loads'] else 99) for r in screen.rows_of(log)]; score = {t: statistics.median(w) + (.3 if len(w) == 1 else 0) for t, w in worths.items()}; todo = sorted(score, key=score.get)[:top]; got = collections.defaultdict(list); best = [99]
def one(job):
    seed, t = job
    if time.time() > end: return
    p = [l.split() for l in t.splitlines()]; g = [l[1] for l in p if l[0] == 'word'], {(int(l[1]), l[2], int(l[3])): int(l[4]) for l in p if l[0] == 'arrow'}; f = os.path.join(out, 'long', f'{int(time.time() * 100)}_{todo.index(t)}_{seed}'); l = screen.build(exe, g, steps, seed, f)
    if not l: return
    w = screen.worth(l); got[t].append(w); open(os.path.join(out, 'long.jsonl'), 'a').write(json.dumps(dict(name='bred, long', moves=g[0][0].count('1'), cycle=len(g[0][0]), seed=seed, steps=steps, loads=l, worth=w, text=t, flyer=os.path.basename(f) + '.flyer')) + '\n')
    if w < best[0]: best[0] = w; print(f'{w:.2f} PL{max(l)}', *sorted(l, reverse=True), os.path.basename(f), flush=True)
with ThreadPoolExecutor(jobs) as pool: list(pool.map(one, [(first + s, t) for s in range(seeds) for t in todo]))
for t in todo: print(f'{score[t]:.2f} (short) ->', sorted(round(w, 2) for w in got[t]))
