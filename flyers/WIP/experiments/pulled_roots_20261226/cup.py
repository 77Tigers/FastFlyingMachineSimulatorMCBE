"""A cup for graphs, for any speed: every round the best third goes on, with three times the steps. cup.py EXE OUT MINUTES JOBS STEPS GRAPHS LOG.. [--children 0.3]
Begins with GRAPHS graphs of the logs (of designs, which have a cost, any of the cheaper half, as the cheapest are all small; otherwise the lightest) and STEPS steps; stops when three are left or the time is up. After the first round a part of the places goes to children (see breed.py) of the best. A graph is judged by all its builds of this round and
the one before, by the limit at which `LEFT` blocks would be too many: one block (`screen.worth`) says little about the next builds (NOTES.md, 04:40). OUT/log.jsonl has all builds."""
import argparse, collections, json, os, random, statistics as st, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
from breed import Space
LEFT = 6
def limit(loads, left=LEFT):
    l = sorted(loads, reverse=True); total = 0
    for n, x in enumerate(l, 1):
        total += x; at = (total - left) / n
        if n == len(l) or l[n] <= at: return at
def main():
    arg = argparse.ArgumentParser(); add = arg.add_argument; add('exe'); add('out'); add('minutes', type=float); [add(n, type=int) for n in ('jobs', 'steps', 'graphs')]; add('logs', nargs='+'); add('--children', type=float, default=.3); add('--rests', type=int, default=2); o = arg.parse_args()
    exe = os.path.abspath(o.exe); os.makedirs(o.out + '/flyers', exist_ok=True); end = time.time() + 60 * o.minutes; rng = random.Random(1); rows = [r for f in o.logs for r in screen.rows_of(f)]; first = {}
    for r in rows: first[r['text']] = min(first.get(r['text'], (99, 99)), (r.get('cost') or 0, limit(r['loads']) if r['loads'] else 99))
    field = sorted(first, key=first.get); field = rng.sample(field[:max(o.graphs, len(field) // 2)], min(o.graphs, len(field))) if first[field[-1]][0] else field[:o.graphs]; p = [l.split() for l in field[0].splitlines()]; words = [l[1] for l in p if l[0] == 'word']; space = Space(exe, words[0].count('1'), len(words[0]), o.rests); seen = collections.defaultdict(list); steps, turn = o.steps, 1
    def parse(t): p = [l.split() for l in t.splitlines()]; return [l[1] for l in p if l[0] == 'word'], {(int(l[1]), l[2], int(l[3])): int(l[4]) for l in p if l[0] == 'arrow'}
    lock = threading.Lock()
    def one(job):
        t, seed = job
        if time.time() > end: return
        f = os.path.join(o.out, 'flyers', f'{turn}_{field.index(t)}_{seed}'); l = screen.build(exe, parse(t), steps, seed, f)
        with lock, open(os.path.join(o.out, 'log.jsonl'), 'a') as log: log.write(json.dumps(dict(name=f'cup round {turn}', moves=space.W[0].count('1'), cycle=space.C, seed=seed, steps=steps, loads=l, worth=screen.worth(l) if l else 99, text=t, flyer=os.path.basename(f) + '.flyer')) + '\n')
        seen[t, turn].append(l)
    while time.time() < end:
        with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(one, [(t, 100 * turn + s) for s in range(1, 3) for t in field]))
        builds = lambda t: [l for k in (turn - 1, turn) for l in seen.get((t, k), ()) if l]; score = {t: st.mean(map(limit, builds(t))) for t in field if builds(t)}; order = sorted(score, key=score.get)
        if not order: break
        top = min((l for t in order for l in builds(t)), key=limit); print(f'round {turn}, {steps} steps: {len(order)} graphs, {score[order[0]]:.2f} to {score[order[-1]]:.2f}; lightest flyer', *sorted(top, reverse=True), flush=True)
        keep = order[:max(3, -(-len(order) // 3))]
        if len(field) <= 3: break
        kids = set()
        for _ in range(3000):
            if len(kids) >= o.children * len(keep): break
            w, a = parse(keep[min(int(rng.expovariate(.3)), len(keep) - 1)]); g = space.of(w, a); mine = min(builds(screen.text((w, a))) or [[]], key=lambda l: limit(l) if l else 99)
            c = space.child(g, rng, mine) if g else None
            if c and screen.whole(space.arrows(c)): kids.add(screen.text(space.arrows(c)))
        field = keep + sorted(kids - set(keep)); steps *= 3; turn += 1
if __name__ == '__main__': main()
