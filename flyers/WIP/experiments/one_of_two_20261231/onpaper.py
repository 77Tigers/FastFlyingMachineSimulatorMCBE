"""Climbs in `burden` (the estimate, no builds) with and without pairs: does a flyer that goes up have lighter graphs? onpaper.py EXE MOVES CYCLE MINUTES OUT [SIZE..]
Two threads per size, one with pairs and one without; with ONLY=up or ONLY=side in the environment both do that.
START=LOG: begins with the best graphs of such a log instead of designs, and then the size is free. RHYTHMS="WORD ..": only these."""
import json, math, os, random, sys, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools'))
import graphs

exe, moves, cycle, minutes, out = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
sizes = list(map(int, sys.argv[6:])) or [8, 12, 16, 20, 24, 32]
spaces = {up: graphs.Space(exe, moves, cycle, up, os.environ.get('RHYTHMS', '').split()) for up in (False, True)}
start = sorted(map(json.loads, open(os.environ['START'])), key=lambda row: row['burden']) if 'START' in os.environ else []
end, lock = time.time() + 60 * minutes, threading.Lock()


def pairs(space, inner):
    return sum(t not in space.can(k, inner[0][s], inner[0][v]) for (v, t), (k, s) in inner[1].items()) if inner else None


def climb(up, size, seed):
    space, rng = spaces[up], random.Random(f'{size} {seed}')

    def say(inner):
        graph = space.graph(inner)
        said = graphs.whole(graph) and graphs.estimate(exe, graph, up)
        return said if said and 'text' in said['timing'] else None
    while time.time() < end:
        # A few designs, then steps from the best of them; anew when nothing has come for long.
        if start:
            row = start[int(rng.expovariate(1 / 15)) % len(start)]
            first = space.inner(graphs.parse(row['text']))
            some = [(s['burden'], first, s) for s in [first and say(first)] if s]
        else:
            some = [(s['burden'], d[0], s) for d in (space.design(size, rng) for _ in range(150)) if d for s in [say(d[0])] if s]
        if not some:
            continue
        now = top = min(some, key=lambda one: one[0])
        quiet, n = 0, 0
        while quiet < 1500 and time.time() < end:
            n += 1
            new = space.child(now[1], rng, [round(x) for x in now[2]['loads']])
            said = new and (start or abs(len(new[0]) - size) <= size // 4) and say(new)
            quiet += 1
            if not said:
                continue
            if said['burden'] < now[0] + .25 * math.exp(-n / 1500) * rng.expovariate(1):
                now = said['burden'], new, said
            if said['burden'] < top[0] - 1e-9:
                top, quiet = now, 0
        with lock, open(out, 'a') as log:
            row = dict(up=up, size=size, burden=top[0], pl=top[2]['pl'], expected=top[2].get('expected'), loads=sorted(top[2]['loads'], reverse=True), pairs=pairs(space, top[1]), tried=n, text=graphs.text(space.graph(top[1]), up))
            log.write(json.dumps(row) + '\n')
            print('up  ' if up else 'side', size, f"{top[0]:.2f} PL{top[2]['pl']:g}", 'moves of pairs:', row['pairs'], len(top[1][0]), 'segments', n, flush=True)


only = os.environ.get('ONLY')
threads = [threading.Thread(target=climb, args=(only == 'up' if only else n == 1, size, n)) for size in sizes for n in range(2)]
for t in threads:
    t.start()
for t in threads:
    t.join()
