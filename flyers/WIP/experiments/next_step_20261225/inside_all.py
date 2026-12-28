"""The same as inside.py for finished flyers only, over many graphs: inside_all.py OUT.jsonl.. (rows with text, loads and the blocks at the end as `last`)"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *
rows = [r for p in sys.argv[1:] for r in t.graphs.rows_of(p) if r['flies'] and r.get('last')]; by = collections.defaultdict(list)
for r in rows: by[r['text']].append(r)
speeds = collections.defaultdict(list)
for text, own in sorted(by.items(), key=lambda x: x[0].split()[1].count('1')):
    y = np.array([end(r['last']['loads']) for r in own]); word = text.split()[1]; moves = word.count('1')
    for h, p in wheels(text):
        a = np.array([around(r['last'], h, p) for r in own]) > 0; u, w = y[a], y[~a]
        if min(len(u), len(w)) < 5: print(f'   {moves} in {len(word)}, {len(own)} flyers, hub {h} in {p}: inside {a.mean():.0%}, too few of one kind'); continue
        d, e = u.mean() - w.mean(), math.sqrt(u.var(ddof=1) / len(u) + w.var(ddof=1) / len(w)); speeds[moves, len(word)].append((d, e)); print(f'   {moves} in {len(word)}, {len(own)} flyers, hub {h} in {p}: inside {a.mean():.0%}, ends {d:+.2f} +- {e:.2f} ({d / e:+.1f})  lightest tenth inside {a[np.argsort(y)[:max(1, len(y) // 10)]].mean():.0%}')
    if not wheels(text): print(f'   {moves} in {len(word)}, {len(own)} flyers: no hub')
for k, v in speeds.items(): d, e = np.array(v).T; w = 1 / e ** 2; print(k, f'{len(v)} hubs: inside ends {d @ w / w.sum():+.3f} +- {w.sum() ** -.5:.3f}')
