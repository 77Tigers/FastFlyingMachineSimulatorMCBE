"""Is a ring of segments like a colouring: does the shape of one joint depend on that of the next? colouring.py OUT.jsonl (from small.py, one ring)"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from shapes import *
def info(a, b):
    """Bits that a says about b."""
    n = len(a); A, B = collections.Counter(a), collections.Counter(b)
    return sum(c / n * np.log2(c * n / A[x] / B[y]) for (x, y), c in collections.Counter(zip(a, b)).items())
def main(path):
    rows = [r for r in t.graphs.rows_of(path) if r['flies']]; top = np.array([max(r['loads']) for r in rows]); rows = [r for r, p in zip(rows, top) if p <= top.min() + 1]
    n = len(rows[0]['loads']); ring = lambda r: (lambda j: [j[s, (s + 1) % n] if (s, (s + 1) % n) in j else j[(s + 1) % n, s] for s in range(n)])(joints(r))
    kinds = {}; J = np.array([[kinds.setdefault(j, len(kinds)) for j in ring(r)] for r in rows]); back = {v: k for k, v in kinds.items()}; rng = np.random.default_rng(0)
    a = J.ravel(); N = collections.Counter(a); common = [k for k, _ in N.most_common(5)]; H = -sum(c / len(a) * np.log2(c / len(a)) for c in N.values())
    print(f'{len(rows)} flyers, {len(kinds)} shapes, {H:.2f} bits per joint; the 5 most common are {sum(N[k] for k in common) / len(a):.0%}')
    for k in common: print('  ', f'{N[k] / len(a):.0%}', [p for _, p in back[k]])
    for d in range(1, n // 2 + 1):
        b = np.roll(J, -d, 1).ravel(); luck = [info(a, np.roll(J[rng.permutation(len(J))], -d, 1).ravel()) for _ in range(50)]
        print(f'{d} further: {info(a, b):.3f} bits shared, luck {np.mean(luck):.3f} +- {np.std(luck):.3f}')
    b = np.roll(J, -1, 1).ravel(); print('pairs: seen / expected if they did not care'); [print('  ', '  '.join(f'{sum((a == x) & (b == y)):4d}/{N[x] * N[y] / len(a):<4.0f}' for y in common)) for x in common]
    w = np.array([end(r['loads']) for r in rows]); sets = collections.defaultdict(list)
    for j, x in zip(J, w): sets[tuple(sorted(common.index(k) + 1 if k in common else 0 for k in j))].append(x)
    print('by which shapes a flyer has (0 is another one): how many, end weight, how many at the lightest PL')
    for k, v in sorted(sets.items(), key=lambda z: np.mean(z[1])):
        if len(v) >= 6: print('  ', k, len(v), f'{np.mean(v):.3f} +- {np.std(v) / len(v) ** .5:.3f}')
    X = np.array([[sum(j == k) for k in common] for j in J], float)
    print('weight against how often each shape is there:', np.round(np.linalg.lstsq(np.c_[X, np.ones(len(X))], w, rcond=None)[0], 3), 'correlation', [round(float(np.corrcoef(X[:, k], w)[0, 1]), 2) for k in range(5)], f'(luck {len(w) ** -.5:.2f})')
if __name__ == '__main__': main(sys.argv[1])
