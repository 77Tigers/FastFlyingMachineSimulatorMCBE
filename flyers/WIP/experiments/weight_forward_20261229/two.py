"""One term for being pulled more than once in place of two, with the strain per segment: two.py LESSON.."""
import collections, sys; import numpy as np; import relearn as L
R = L.rows(sys.argv[1:]); many = collections.Counter(r[5] for r in R); R = [r for r in R if many[r[5]] >= 20]
for how in ('2 or more', 'only 2', '2 or 3'):
    Q = []
    for r in R:
        F = r[1].copy(); g = F[:, 2] + 1; F[:, 2] = {'2 or more': g >= 2, 'only 2': g == 2, '2 or 3': (g >= 2) & (g < 4)}[how]; Q.append((r[0], F, *r[2:]))
    groups = sorted({r[5] for r in Q}); np.random.default_rng(1).shuffle(groups); half = [set(groups[i::4]) for i in range(4)]; e, c = [], []
    for keep in ([2, 7, 8], [2, 7]):
        e, c = [], []; start = L.OLD.copy(); start[9] = 0; start[8] = np.log(2) if len(keep) == 3 else np.log(.75)
        for h in half:
            A, B = L.pack([r for r in Q if r[5] not in h]), L.pack([r for r in Q if r[5] in h]); p = L.fit(A, keep, start); m = np.clip(L.miss(p, B), -3, 3); e.append((m ** 2).mean() ** .5); c.append(np.corrcoef(L.off(L.say(p, B), B[5]), L.off(B[4], B[5]))[0, 1])
        print(how, keep, np.round(e, 3), np.round(c, 3), np.round(p, 2), flush=True)
