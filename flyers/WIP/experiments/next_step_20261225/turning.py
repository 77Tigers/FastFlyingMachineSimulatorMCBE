"""How often does a ring turn while you walk along it once, seen from the front (1 is a pentagon, 2 a pentagram, 0 an eight)? It needs no middle. turning.py OUT.jsonl.. (from small.py)
Of the joints of the ring, and of the segments (the middle of their pistons)."""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from shapes import *


def turning(p):
    d = np.roll(p, -1, 0) - p; a = np.arctan2(d[:, 1], d[:, 0]); e = (np.roll(a, -1) - a + np.pi) % (2 * np.pi) - np.pi; return abs(round(e.sum() / 2 / np.pi))
def points(r, n=5):
    j, s = [[] for _ in range(n)], [[] for _ in range(n)]
    for v, q, y, z, x in r['last']['pistons']:
        if v < n and q < n: j[q].append((y, z)); s[q].append((y, z)); s[v].append((y, z))
    return np.array([np.mean(c, 0) for c in j]), np.array([np.mean(c, 0) for c in s])
if __name__ == '__main__':
    for path in sys.argv[1:]:
        rows = [r for r in t.graphs.rows_of(path) if r['flies'] and r['last']]; print(os.path.basename(path)); by = collections.defaultdict(list)
        for r in rows: j, s = points(r); by[turning(j), turning(s)].append((max(r['loads']), r['seed']))
        for k, v in sorted(by.items()): print(f'   turns of the joints {k[0]}, of the segments {k[1]}: {len(v)} flyers, PL', ' '.join(f'{p}:{n}' for p, n in sorted(collections.Counter(p for p, _ in v).items())), '' if len(v) > 20 else f'seeds {[s for _, s in v]}')
