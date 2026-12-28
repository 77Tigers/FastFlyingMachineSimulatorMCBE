"""Two loops of a flyer go round the same way or against each other, seen from the front: a choice with two answers that is the same for the mirror image. ways_round.py FINISHED.jsonl..
Which pairs are forced (nearly always the same answer) and which are free, does the answer stay from round 3 to the end, and does it make flyers lighter?"""
import math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from rings import *
rows = [r for p in sys.argv[1:] for r in t.graphs.rows_of(p) if r['flies']]; allz, kept, moved = [], [], []
for text in dict.fromkeys(r['text'] for r in rows):
    own = [r for r in rows if r['text'] == text]; L = loops(text); y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early')); y = (y - y.mean()); N = len(own)
    A, B = (np.array([[ring(r[k], p)[1] for p in L] for r in own]) for k in ('early', 'last')); print(own[0]['moves'], 'in a row,', N, 'flyers, loops', [len(p) for p in L])
    for i in range(len(L)):
        for j in range(i):
            share = len(set(L[i]) & set(L[j])); a, b = A[:, i] * A[:, j], B[:, i] * B[:, j]
            ok = (a != 0) & (b != 0); p, q = (a[ok] > 0).mean(), (b[ok] > 0).mean(); stay = (a[ok] == b[ok]).mean(); luck = p * q + (1 - p) * (1 - q)
            u, v = y[a > 0], y[a < 0]; line = f'   {j}-{i} share {share} segments: same way {p:4.0%} after round 3, {q:4.0%} at the end'
            if min(len(u), len(v)) >= 8:
                d = u.mean() - v.mean(); z = d / math.sqrt(u.var(ddof=1) / len(u) + v.var(ddof=1) / len(v)); allz.append(z); kept.append((stay - luck) / (1 - luck)); line += f'; answer stays {stay:.0%} (luck {luck:.0%}); same way ends {d:+.2f} ({z:+.1f} errors)'
            else: line += '; FORCED'
            print(line)
z = np.array(allz); print(f'{len(z)} free pairs: the answer is kept {np.mean(kept):.0%} of the way from luck to always; effect on the end: errors squared {np.mean(z ** 2):.2f} (luck 1), largest {abs(z).max():.1f}')
