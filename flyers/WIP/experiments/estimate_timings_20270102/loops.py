"""Loops of equal segments, one for each start time, on paper: loops.py EXE MOVES/CYCLE OUT SECONDS THREADS
Segment i moves like segment 0, i ticks later. It is pushed by the segments i + a and pulled by i + b, for every way to share out its moves over at most two pushers and two pullers, and every rhythm. OUT.jsonl gets the best. Those that can be built have no back: nothing in them is special."""
import itertools, json, os, random, sys, threading, time
sys.path.append('../../../../tools'); import graphs
from promise import rhythms
def ways(m, c):
    """Lists of (kind, offset, moves)."""
    def parts(n): return [(n,)] * (n > 0) + [(k, n - k) for k in range(1, n)] or [()]
    for p in range(m + 1):
        for push, pull in itertools.product(parts(p) if p else [()], parts(m - p) if p < m else [()]):
            for a in itertools.permutations(range(1, c), len(push)):
                for b in itertools.permutations(range(1, c), len(pull)):
                    if (len(push) < 2 or push[0] != push[1] or a[0] < a[1]) and (len(pull) < 2 or pull[0] != pull[1] or b[0] < b[1]): yield [*(('push', x, n) for x, n in zip(a, push)), *(('pull', x, n) for x, n in zip(b, pull))]
if __name__ == '__main__':
    exe, (m, c), out, seconds, threads = os.path.abspath(sys.argv[1]), map(int, sys.argv[2].split('/')), sys.argv[3], float(sys.argv[4]), int(sys.argv[5])
    R = rhythms(m, c); W = list(ways(m, c)); all_ = [(len(w), sum(x != '0' for x in ()), random.random(), r, w) for r in R for w in W]; all_.sort(key=lambda x: (x[0], x[2])); print(len(R), 'rhythms', len(W), 'ways', len(all_), 'loops', {k: sum(x[0] == k for x in all_) for k in range(1, 5)}, flush=True)
    todo, lock, found, end, count = iter(all_), threading.Lock(), [], time.time() + seconds, [0, 0]
    def work():
        while time.time() < end:
            with lock: one = next(todo, None)
            if not one: return
            r, w = one[3], one[4]; words = [r[-i % c:] + r[:-i % c] if i % c else r for i in range(c)]
            g = (words, {(i, kind, (i + x) % c): n for i in range(c) for kind, x, n in w}); count[0] += 1
            if len(g[1]) < c * len(w) or not graphs.whole(g): continue
            s = graphs.estimate(exe, g)
            if s and 'text' in s['timing']:
                with lock: count[1] += 1; found.append((s['expected'], max(s['loads']), r, w, graphs.text(g), s['loads']))
    T = [threading.Thread(target=work) for _ in range(threads)]; [t.start() for t in T]; [t.join() for t in T]; found.sort(key=lambda x: x[0]); print(count, 'asked, with a timing')
    for f in found[:12]: print(round(f[0], 2), f[1], f[2], f[3])
    with open(out + '.jsonl', 'w') as o:
        for f in found[:300]: o.write(json.dumps(dict(expected=f[0], rhythm=f[2], way=f[3], text=f[4], size=c)) + '\n')
