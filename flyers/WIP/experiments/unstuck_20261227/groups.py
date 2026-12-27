"""Groups of segments that could move together. springs: the arrows are springs, the slowest eigenvectors say what moves together easily; chance: connected groups of the same sizes at random; one: every segment alone."""
from lab import *
def springs_of(g):
    a, n = arrows(g); L = np.zeros((n, n))
    for v, s, m in a: L[v, v] += m; L[s, s] += m; L[v, s] -= m; L[s, v] -= m
    return np.linalg.eigh(L)
def springs(g, count=4):
    """Every way to cut one of the slowest vectors in two: the smaller side."""
    values, vectors = springs_of(g); n = len(values); out = []
    for k in range(1, 1 + min(count, n - 1)):
        order = np.argsort(vectors[:, k])
        for cut in range(2, n - 1): side = order[:cut] if cut <= n / 2 else order[cut:]; out.append(sorted(map(int, side)))
    return [x for x in out if 2 <= len(x) <= n // 2]
def chance(g, seed=1):
    a, n = arrows(g); rng = np.random.default_rng(seed); near = [{s for v, s, _ in a if v == i} | {v for v, s, _ in a if s == i} for i in range(n)]; out = []
    for size in [len(x) for x in springs(g)]:
        group = {int(rng.integers(n))}
        while len(group) < size: group.add(int(rng.choice(sorted(set().union(*(near[i] for i in group)) - group))))
        out.append(sorted(group))
    return out
one = lambda g: [[i] for i in range(arrows(g)[1])]
text = lambda groups: ','.join('-'.join(map(str, x)) for x in groups)
if __name__ == '__main__':
    for g in GRAPHS: print(g, 'slowest eigenvalues', np.round(springs_of(g)[0], 2)[:6], '\n  springs', text(springs(g))[:300], '\n  chance ', text(chance(g))[:300])
