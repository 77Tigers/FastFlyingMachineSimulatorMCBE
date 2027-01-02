"""What can a timing reach, on paper? promise.py EXE OUT SECONDS THREADS MOVES/CYCLE..   For each timing: random designs, then small changes of the best ones, for SECONDS, always judged by what the estimate expects a usual build to get. OUT.jsonl gets the best graphs. At most RHYTHMS rhythms, those with the fewest rests first."""
import itertools, json, os, random, sys, threading, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
RHYTHMS = 14
def rhythms(m, c):
    """Every way to put the rests between the moves, once for all start times: the ones in fewest places first."""
    out = {}
    for cut in itertools.combinations(range(c - 2 * m + m - 1), m - 1):
        gaps = [b - a - 1 for a, b in zip((-1, *cut), (*cut, c - 2 * m + m - 1))]; w = ''.join('10' + '0' * g for g in gaps); key = min(w[k:] + w[:k] for k in range(c)); out[key] = (sum(g > 0 for g in gaps), key)
    return sorted(out, key=out.get)
if __name__ == '__main__':
    exe, out, seconds, threads = os.path.abspath(sys.argv[1]), open(sys.argv[2] + '.jsonl', 'a'), float(sys.argv[3]), int(sys.argv[4])
    for spec in sys.argv[5:]:
        m, c = map(int, spec.split('/')); R = rhythms(m, c); t = time.time(); S = graphs.Space(exe, m, c, rhythms=R[:RHYTHMS]); made = time.time() - t; end = time.time() + seconds; pool = []; lock = threading.Lock(); asked = [0, 0]; seen = set()
        def look(inner):
            g = S.graph(inner); key = graphs.text(g)
            if key in seen or not graphs.whole(g): return
            seen.add(key); said = graphs.estimate(exe, g); asked[0] += 1
            if not said or 'text' not in said['timing']: asked[1] += 1; return
            with lock: pool.append((said['expected'], key, inner, said['loads'])); pool.sort(key=lambda p: p[:2]); del pool[60:]
        def work(k):
            rng = random.Random(f'{spec} {k}')
            while time.time() < end:
                if time.time() < end - .7 * seconds or not pool:
                    d = S.design(rng.randint(4, 16), rng)
                    if d: look(d[0])
                else:
                    with lock: p = pool[int(len(pool) * rng.random() ** 2)]
                    new = S.child(p[2], rng, [round(x) for x in p[3]])
                    if new: look(new)
        T = [threading.Thread(target=work, args=(k,)) for k in range(threads)]; [x.start() for x in T]; [x.join() for x in T]
        for e, key, inner, loads in pool[:10]: out.write(json.dumps(dict(name=spec, expected=e, guess=loads, text=key, size=len(loads), loads=None, seed=0)) + '\n')
        out.flush(); best = pool[0] if pool else None; print(f'{spec:6} {10 * m / c:.2f} bps, slack {c - 2 * m - 4}, {len(R)} rhythms, {len(S.words)} words ({made:.0f} s), {asked[0]} asked, {asked[1]} without timing: best {[round(p[0], 1) for p in pool[:5]]}, {len(best[3]) if best else 0} segments {best[3] if best else ""}', flush=True)
