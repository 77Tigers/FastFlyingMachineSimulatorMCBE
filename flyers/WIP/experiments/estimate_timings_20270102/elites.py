"""The lightest graphs on paper of every size at once: elites.py EXE OUT MOVES/CYCLE SECONDS THREADS SEED KEEP NEAR RANK USUAL
Each try: a random size; a new design of that size, or a changed copy of one of the KEEP lightest of a size that is at most a factor NEAR off (RANK: how much the lightest are preferred)."""
import json, math, os, random, sys, threading, time
sys.path.append('../../../../tools'); import graphs
exe, out, speed, seconds, threads, seed, keep, near, rank, usual = os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:]
(m, c), seconds, threads, keep, near, rank, usual = map(int, speed.split('/')), float(seconds), int(threads), int(keep), float(near), float(rank), float(usual)
space, lock, best, begun, asked, seen = graphs.Space(exe, m, c, False, ()), threading.Lock(), {}, time.time(), [0], set()
def work(number):
    rng = random.Random(f'{seed} {number}')
    while (t := time.time() - begun) < seconds:
        size = max(3, round(usual * math.exp(rng.gauss(0, float(os.environ.get("SPREAD", ".6"))))))
        with lock: pool = sorted((d for s in best if size / near <= s <= size * near for d in best[s]), key=lambda d: d[0])
        if not pool or rng.random() < .1: made = space.design(size, rng); inner = made and made[0]
        else: d = pool[min(int(rng.expovariate(rank)), len(pool) - 1)]; inner = space.child(d[1], rng, [round(x) for x in d[2]])
        if not inner: continue
        g = space.graph(inner); key = graphs.text(g); name = hash(key)
        if name in seen or not graphs.whole(g): continue
        seen.add(name); s = graphs.estimate(exe, g); asked[0] += 1
        if s and 'text' in s['timing']:
            with lock: best[len(g[0])] = sorted([*best.get(len(g[0]), []), (s['expected'], inner, s['loads'], key)], key=lambda d: d[0])[:keep]
T = [threading.Thread(target=work, args=(n,)) for n in range(threads)]
[t.start() for t in T]; [t.join() for t in T]
with open(out + '.jsonl', 'a') as f:
    for s in sorted(best):
        for e, _, loads, key in best[s][:8]: f.write(json.dumps(dict(expected=e, size=s, text=key)) + '\n')
print(sys.argv[3:], asked[0], 'asked:', ' '.join(f'{s}:{best[s][0][0]:.2f}' for s in sorted(best)), flush=True)
