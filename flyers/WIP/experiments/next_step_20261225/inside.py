"""Is a hub inside the ring of its partners? inside.py FINISHED.jsonl..
A hub and a loop around it in the graph: a loop of partners of which at least 3 are also partners of one segment that is not in it. Seen from the front that segment is inside the loop or outside."""
import math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from rings import *


def wheels(text):
    near = collections.defaultdict(set)
    for v, _, s in t.graphs.parse(text)[1]: near[v].add(s); near[s].add(v)
    return [(h, p) for p in loops(text) for h in near if h not in p and len(near[h] & set(p)) >= 3]
def around(r, h, loop):
    """How often the loop goes round the hub, 0 is outside; and its smallest angle to that: the least of the parts that it sees of the sides."""
    c, m = collections.defaultdict(list), []
    for v, s, y, z, x in r['pistons']:
        if s in loop and v in loop:
            i, j = loop.index(s), loop.index(v)
            if (j - i) % len(loop) in (1, len(loop) - 1): c[i if (j - i) % len(loop) == 1 else j].append((y, z))
        if h in (v, s): m.append((y, z))
    p = np.array([np.mean(c[k], 0) for k in range(len(loop))]) - np.mean(m, 0); a = np.arctan2(p[:, 1], p[:, 0]); d = (np.roll(a, -1) - a + np.pi) % (2 * np.pi) - np.pi
    return abs(round(d.sum() / 2 / np.pi))


if __name__ == '__main__':
    for path in sys.argv[1:]:
        rows = [r for r in t.graphs.rows_of(path) if r['flies']]; print(os.path.basename(path))
        for text in dict.fromkeys(r['text'] for r in rows):
            own = [r for r in rows if r['text'] == text]; y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early')); rest = y - np.polyval(np.polyfit(W, y, 1), W)
            for h, p in wheels(text):
                a, b = (np.array([around(r[k], h, p) for r in own]) > 0 for k in ('early', 'last'))
                def diff(v, k): u, w = v[k], v[~k]; d = u.mean() - w.mean(); return f'{d:+.2f} ({d / math.sqrt(u.var(ddof=1) / len(u) + w.var(ddof=1) / len(w)):+.1f} errors)' if min(len(u), len(w)) > 4 else 'too few'
                print(f'   {own[0]["moves"]} in a row, {len(own)} flyers, hub {h}, loop {p}: inside {a.mean():.0%} after round 3, {b.mean():.0%} at the end, stays {np.mean(a == b):.0%}; inside ends {diff(y, a)}, beside the weight {diff(rest, a)}; at round 3 {diff(W, a)}; inside at the end {diff(y, b)}')
                print('      from round 3 to the end:', ', '.join(f'{"inside" if u else "outside"} to {"inside" if v else "outside"} {np.sum((a == u) & (b == v))} ({y[(a == u) & (b == v)].mean():.2f})' for u in (True, False) for v in (True, False) if np.sum((a == u) & (b == v))))
