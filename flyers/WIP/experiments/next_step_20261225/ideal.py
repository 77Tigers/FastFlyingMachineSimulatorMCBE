"""How far are flyers from what the estimate from the graph takes for granted: every segment as short as its pistons allow, all in a row along x, and nothing in anybody's way?
    ideal.py EXE BLOCKS.jsonl    (EXE's estimate has to say `back` and `front`)"""
import math, os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end, lean, mean_shift


def of(exe, text):
    """The estimate for a graph with its own timing."""
    t.graphs.loads_of(exe, t.graphs.parse(text)); return t.graphs.open_ones.last


def measures(r, ideal):
    f = t.Flyer(r); n = f.n; back, front = np.array(ideal['back']), np.array(ideal['front'])
    glue = np.array([sum(1 for s, kind, *_ in r['cells'] if s == k and not kind) for k in range(n)], float); power = np.array([sum(1 for s, kind, *_ in r['cells'] if s == k and kind) for k in range(n)], float)
    riders = f.loads - glue - power; parts = ideal['parts']; want = lambda *names: np.array([sum(p[k] for k in names) for p in parts])
    needed = [np.array(sorted(f.needed[s])) if f.needed[s] else np.array(f.of[s] or [(0, 0, 0)]) for s in range(n)]
    long = np.array([c[:, 2].max() - c[:, 2].min() for c in needed], float); side = np.array([(c[:, :2].max(0) - c[:, :2].min(0)).sum() for c in needed], float)
    middle = np.array([(c[:, 2].max() + c[:, 2].min()) / 2 for c in needed]); off = middle - (back + front) / 2; off -= np.median(off)
    shift = np.array([mean_shift(w) for w in f.words]); h = (back + front) / 2 + shift; arrows = t.graphs.parse(r['text'])[1]
    best = sum((h[v] - h[s]) * (1 if k == 'push' else -1) * m for (v, k, s), m in arrows.items()) / sum(arrows.values())
    w = f.heavy
    return dict(lean=lean(r), ideal_lean=best, off_place=float(np.sqrt((off ** 2).mean())), off_place_heavy=float(np.sqrt(w @ off ** 2)), too_long=float((long - (front - back)).sum() / n), too_long_heavy=float(w @ (long - (front - back))), sideways=float(side.sum() / n), sideways_heavy=float(w @ side),
        surplus=float((f.loads - ideal['loads']).sum() / n), more_glue=float((glue - want('glue')).sum() / n), more_power=float((power - want('redstone', 'power')).sum() / n), more_riders=float((riders - want('pistons')).sum() / n))  # per segment only to compare graphs with each other: no score


def main():
    exe = os.path.abspath(sys.argv[1]); rows = [r for log in sys.argv[2:] for r in t.graphs.rows_of(log)]
    ideals = {g: of(exe, g) for g in {r['text'] for r in rows}}
    G = np.array([r['text'] for r in rows]); y = np.array([np.mean([end(e) for e in r['ends']]) for r in rows]); W = np.array([r['features']['weight'] for r in rows]); M = [measures(r, ideals[r['text']]) for r in rows]; names = list(M[0]); X = np.array([[m[k] for k in names] for m in M])
    ends = np.array([np.mean([sum(e) for e in r['ends']]) / len(r['loads']) for r in rows]); ideal = np.array([sum(ideals[r['text']]['loads']) / len(r['loads']) for r in rows])
    speed = np.array([(r['moves'], r['cycle']) for r in rows])
    for m in sorted(set(map(tuple, speed))):
        k = (speed == m).all(1); print(f'{m[0]}/{m[1]}:', ', '.join(f'{n} {v:.2f}' for n, v in zip(names, X[k].mean(0))), f'| surplus at the end {(ends - ideal)[k].mean():.2f}')
    for g in set(G):
        for v in (X, y, W): v[G == g] -= v[G == g].mean(0)
    def fit(cols):
        A = np.column_stack([W, *(X[:, names.index(c)] for c in cols)]); A = A / A.std(0); c = np.linalg.lstsq(A, y, rcond=None)[0]; e = y - A @ c; se = np.sqrt(e.var() * np.diag(np.linalg.inv(A.T @ A))); said = np.zeros(len(y))
        for g in set(G): B = A[G != g]; said[G == g] = A[G == g] @ np.linalg.solve(B.T @ B + 20 * np.eye(B.shape[1]), B.T @ y[G != g])
        return ', '.join(f'{n} {v:+.1f}' for n, v in zip(cols, (c / se)[1:])), np.corrcoef(said, y)[0, 1]
    print(f'weight alone: {fit([])[1]:.3f} on other graphs. With (in standard errors):')
    for c in names:
        if X[:, names.index(c)].std() > 1e-6: print('  %-28s %.3f   | beside lean: %s' % (*fit([c]), fit(['lean', c])[0] if c != 'lean' else ''))
    for c in (['more_glue', 'more_power', 'more_riders'], ['lean', 'more_glue', 'more_power', 'more_riders'], ['lean', 'off_place', 'too_long', 'sideways']): print('  %s  %.3f' % fit(c))
    print('goes with lean inside of a graph:', ', '.join(f'{n} {np.corrcoef(X[:, names.index("lean")], X[:, k])[0, 1]:+.2f}' for k, n in enumerate(names) if X[:, k].std() > 1e-6 and n != 'lean'))


if __name__ == '__main__': main()
