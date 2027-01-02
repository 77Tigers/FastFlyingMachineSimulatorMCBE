"""Does a segment weigh more when it is on a loop of pushes? loops.py LESSON.. The two terms of `burden` and one for loops, by the length of the shortest loop."""
import collections, json, sys; import numpy as np; import relearn as L
R, on = L.rows(sys.argv[1:]), []
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)):
        q = collections.defaultdict(set); [q[s].add(v) for v, k, s, c in r['arrows'] if k == 'push']; n = len(r['words']); short = np.zeros(n)
        for i in range(n):
            seen, now, d = {i}, {i}, 0
            while now and not short[i]:
                d += 1; now = {y for x in now for y in q[x]}
                if i in now: short[i] = d
                now -= seen; seen |= now
        on.append(short)
for speed in (None, 3.33, 3.0):
    for how, get in {'no term': lambda s: s * 0, 'any loop': lambda s: s > 0, 'loop of 3 or less': lambda s: (s > 0) & (s < 4), '1 / length': lambda s: np.divide(1, s, out=np.zeros(len(s)), where=s > 0)}.items():
        Q = []
        for r, s in zip(R, on):
            if speed and r[4] != speed: continue
            F = r[1].copy(); F[:, 2] = F[:, 2] > 0; F[:, 0] = get(s); Q.append((r[0], F, *r[2:]))
        many = collections.Counter(r[5] for r in Q); Q = [r for r in Q if many[r[5]] >= 20]; groups = sorted({r[5] for r in Q}); np.random.default_rng(1).shuffle(groups); half = [set(groups[i::4]) for i in range(4)]
        start = L.OLD.copy(); start[9] = 0; start[8] = np.log(.75); e, c, ps = [], [], []
        for h in half:
            A, B = L.pack([r for r in Q if r[5] not in h]), L.pack([r for r in Q if r[5] in h]); p = L.fit(A, [0, 2, 7], start); m = np.clip(L.miss(p, B), -3, 3); e.append((m ** 2).mean() ** .5); c.append(np.corrcoef(L.off(L.say(p, B), B[5]), L.off(B[4], B[5]))[0, 1]); ps.append(p[0])
        print(speed or 'all', f'{how:20}', np.round(e, 3), np.round(c, 3), 'weight', np.round(ps, 2), flush=True)
