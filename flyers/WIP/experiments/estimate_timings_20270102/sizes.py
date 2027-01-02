"""How light does a graph of each size get on paper? sizes.py EXE OUT MOVES/CYCLE SECONDS SEED SIZE..   Every size in its own thread: designs first, then small changes of the best ones, never smaller than SIZE. OUT.jsonl gets the best of each."""
import json, os, random, sys, threading, time
sys.path.append('../../../../tools'); import graphs
WIDE = 20
exe, out, (m, c), seconds, seed, sizes = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3].split('/')), float(sys.argv[4]), sys.argv[5], list(map(int, sys.argv[6:]))
S = graphs.Space(exe, m, c, False, ())
def work(size):
    rng, pool, seen, begin, n = random.Random(f'{seed} {size}'), [], set(), time.time(), 0
    def look(inner):
        nonlocal pool, n
        g = S.graph(inner); key = graphs.text(g)
        if len(g[0]) < size or key in seen or not graphs.whole(g): return
        seen.add(key); n += 1; s = graphs.estimate(exe, g)
        if s and 'text' in s['timing']: pool = sorted([*pool, (s['expected'], n, inner, s['loads'])], key=lambda p: p[:2])[:WIDE]
    while time.time() < begin + seconds:
        if time.time() < begin + seconds / 5 or not pool:
            d = S.design(size + rng.randrange(3), rng)
            if d: look(d[0])
        else:
            p = pool[min(int(rng.expovariate(.3)), len(pool) - 1)]; new = S.child(p[2], rng, [round(x) for x in p[3]])
            if new: look(new)
    with open(out + '.jsonl', 'a') as f:
        for e, _, inner, loads in pool[:10]: f.write(json.dumps(dict(expected=e, size=len(loads), text=graphs.text(S.graph(inner)))) + '\n')
    print(f'at least {size}: expected {pool[0][0]:.2f} with {len(pool[0][3])} segments, {n} asked, loads', *sorted(pool[0][3], reverse=True), flush=True)
T = [threading.Thread(target=work, args=(s,)) for s in sizes]; [t.start() for t in T]; [t.join() for t in T]
