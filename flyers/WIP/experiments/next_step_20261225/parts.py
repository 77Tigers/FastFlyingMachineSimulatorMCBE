"""Is there one bad part? parts.py FOLDER TRIES: from the tries of again.py with a set. For every start: how different are its parts, beside what the same part gives twice?"""
import sys; from again import *
d = {}
for r in rows(sys.argv[1]):
    if r['config'].count(',') == 4 and r['tries'] and r['tries'][-1]['end']: d.setdefault((r['start'], r['config'].split(',')[4]), []).append(weight(r['tries'][-1]['end']) - weight(r['begin']))
S = sorted({k[0] for k in d}); P = sorted({k[1] for k in d} - {'3-4-6'}); T = min(int(sys.argv[2]), max(map(len, d.values())))  # 3-4-6 has the same joints as 3-4-5
A = np.array([[(d.get((s, p), []) + [np.nan] * T)[:T] for p in P] for s in S]); M = np.nanmean(A, 2); noise = np.nanmean(np.nanvar(A, axis=2, ddof=1))
start, part = np.nanmean(M, 1, keepdims=True), np.nanmean(M, 0, keepdims=True); rest = M - start - part + np.nanmean(M); n, m = M.shape
both = np.nansum(rest ** 2) / ((n - 1) * (m - 1)) - noise / T
print(f'{n} flyers, {m} parts, {T} tries each. Spread (standard deviation) of the gain from: luck of one try {noise ** .5:.2f}; which flyer {max(0, np.var(start, ddof=1) - noise / T / m) ** .5:.2f}; which part, the same for all {max(0, np.nanvar(part, ddof=1) - noise / T / n) ** .5:.2f}; this part in this flyer {max(0, both) ** .5:.2f} (variance {both:+.3f} +- {noise / T * (2 / ((n - 1) * (m - 1))) ** .5 * 1.0:.3f} by luck)')
# The best part by the first try, looked at in the second: that is what repeats
heavy = np.argsort([-weight(next(r['begin'] for r in rows(sys.argv[1]) if r['start'] == s)) for s in S])
for name, some in (('all', range(n)), ('heaviest quarter', heavy[:n // 4]), ('lightest quarter', heavy[-(n // 4):])):
    b = []
    for i in some:
        for t in range(T):
            others = np.nanmean(np.delete(A[i], t, 1), 1); j = int(np.nanargmin(A[i, :, t])); b.append((others[j], A[i, j, t], np.nanmean(others), i))
    b = np.array(b); per = [np.nanmean((b[:, 0] - b[:, 2])[b[:, 3] == i]) for i in some]; print(f'{name}: best part in one try {b[:, 1].mean():+.2f}, the same part in the other tries {np.nanmean(b[:, 0]):+.2f}, any part {b[:, 2].mean():+.2f}; the best part repeats {np.mean(per):+.2f} +- {np.std(per, ddof=1) / len(per) ** .5:.2f}')
order = np.argsort(part[0]); print('parts, gain:', ' '.join(f'{P[j]} {part[0][j]:+.2f}' for j in order))
