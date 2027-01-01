"""Rounds of: climb on paper from the graphs that gave the lightest flyers, build the best new ones once, give the best of all a few long builds.
rounds.py EXE MOVES/CYCLE MINUTES JOBS OUT [--up] [--rhythms WORD ..] [--paper MIN] LOG..
Graphs on paper are compared by `burden` of the estimate, builds by `level` of tools/next_step.py. OUT/log.jsonl has all builds, OUT/paper.jsonl what was climbed to; the same OUT again goes on."""
import argparse, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools'))
import graphs, next_step

arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
arg.add_argument('exe'); arg.add_argument('speed'); arg.add_argument('minutes', type=float); arg.add_argument('jobs', type=int); arg.add_argument('out'); arg.add_argument('logs', nargs='*')
arg.add_argument('--up', action='store_true'); arg.add_argument('--rhythms', nargs='+', default=()); arg.add_argument('--paper', type=float, default=4, help='minutes of climbing per round')
arg.add_argument('--wide', type=int, default=60, help='so many new graphs per round are built'); arg.add_argument('--deep', type=int, default=12, help='so many of all get long builds')
arg.add_argument('--grow', type=int, help='first lets the graphs grow to about so many segments, each to another size; then every size gets its turn'); arg.add_argument('--steps', type=int, nargs=2, default=(30000, 120000))
o = arg.parse_intermixed_args()
exe, end, lock = os.path.abspath(o.exe), time.time() + 60 * o.minutes, threading.Lock()
os.makedirs(o.out + '/flyers', exist_ok=True)
log, space = o.out + '/log.jsonl', graphs.Space(exe, *map(int, o.speed.split('/')), o.up, o.rhythms)
level = lambda row: float(next_step.level(row['loads']))
best, built = {}, {}  # by text: the lightest build, and how many long ones there were


def see(row):
    text = row['text']
    built[text] = built.get(text, 0) + (row['steps'] >= o.steps[1])
    if row['loads'] and (text not in best or level(row) < level(best[text])):
        best[text] = row


for path in (*o.logs, log):
    for row in graphs.rows_of(path):
        if 'loads' in row and bool(row.get('up')) == o.up and len(graphs.parse(row['text'])[0][0]) == space.cycle:
            see(row)
on_paper = {}


def climb(seed, until):
    rng = random.Random(seed)

    def say(inner):
        graph = space.graph(inner)
        said = graphs.whole(graph) and graphs.estimate(exe, graph, o.up)
        return said if said and 'text' in said['timing'] else None
    ranked = sorted(best.values(), key=level)
    while time.time() < until:
        row = ranked[int(rng.expovariate(1 / 8)) % len(ranked)]
        first = space.inner(graphs.parse(row['text']))
        said = first and say(first)
        if not said:
            continue
        now, quiet, size = (said['burden'], first, said), 0, 0
        if o.grow:
            size = max(len(first[0]), round(o.grow * 2 ** rng.gauss(0, .5)))
            while len(now[1][0]) < size and time.time() < until:  # the lightest of some larger ones
                more = [new for new in (space.child(now[1], rng, None) for _ in range(400)) if new and len(new[0]) > len(now[1][0])][:20]
                said = [(s['burden'], new, s) for new in more for s in [say(new)] if s]
                if not said:
                    break
                now = min(said, key=lambda one: one[0])
        while quiet < 400 and time.time() < until:
            quiet += 1
            new = space.child(now[1], rng, [round(x) for x in now[2]['loads']])
            said = new and (not size or abs(len(new[0]) - size) < 3) and say(new)
            if said and said['burden'] < now[0] + .1 * rng.expovariate(1):
                quiet *= said['burden'] >= now[0]
                now = said['burden'], new, said
                with lock:
                    on_paper[graphs.text(space.graph(new), o.up)] = said['burden']


def build(job):
    text, steps, seed = job
    left = end - time.time()
    if left < 20:
        return None
    graph, name = graphs.parse(text), f'{int(time.time() * 1000)}_{seed}'
    began = time.time()
    try:
        loads = graphs.build(exe, graph, steps, seed, f'{o.out}/flyers/{name}', builders=1, up=o.up, seconds=left)
    except Exception:  # the time is over
        return None
    row = dict(name='round', moves=space.m, cycle=space.cycle, up=o.up, size=len(graph[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - began, 1), text=text, burden=on_paper.get(text), flyer=name + '.flyer' if loads else None)
    with lock:
        if loads and best and level(row) > min(map(level, best.values())) + .5:
            os.remove(f'{o.out}/flyers/{name}.flyer')
            row['flyer'] = None
        with open(log, 'a') as f:
            f.write(json.dumps(row) + '\n')
        see(row)
    return row


def show(what, rows):
    rows = sorted((r for r in rows if r and r['loads']), key=level)
    print(f'{(end - time.time()) / 60:.0f} min left, {what}: {len(rows)} builds;', '; '.join(f"PL{max(r['loads'])} {level(r):.2f} ({r['size']} segments) {r['flyer'] or ''}" for r in rows[:3]), flush=True)


number = len(graphs.rows_of(log))
with ThreadPoolExecutor(o.jobs) as pool:
    while time.time() < end - 60:
        number += 1
        on_paper.clear()
        until = min(end, time.time() + 60 * o.paper)
        list(pool.map(lambda k: climb(f'{number} {k}', until), range(o.jobs)))
        new = sorted((t for t in on_paper if t not in built), key=on_paper.get)
        if o.grow:
            place = {}
            for text in new:
                size = text.count('word')
                place[text] = place[size] = place.get(size, 0) + 1
            new.sort(key=place.get)
        print(len(new), 'new graphs on paper, burden', *(round(on_paper[t], 2) for t in new[:5]), flush=True)
        show('once', pool.map(build, [(t, o.steps[0], random.randrange(10 ** 6)) for t in new[:o.wide]]))
        # Long builds: for those that may become the best, and each one more only for what is still light after the last.
        ranked = sorted(best, key=lambda t: level(best[t]) + .15 * built[t])
        show('long', pool.map(build, [(t, o.steps[1], random.randrange(10 ** 6)) for t in ranked[:o.deep] for _ in range(2)]))
