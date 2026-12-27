"""8: what does a flyer keep from its start? Scrambled for MIX placements at heat 0.6 (with another seed each), then cooled from 0.15 in 16,000 placements, 4 times per flyer.   basin.py MIX GRAPH..
Two flyers are compared by how far their segments are from each other, seen from the front and along the flight, so turning and mirroring do not matter."""
import sys; import sched, lab; from sched import *
lab.EXE = lab.EXE.replace('gc-lab4.exe', 'gc-lab9.exe')
def far(shape):
    m = np.array(shape['middle']); i, j = np.triu_indices(len(m), 1); d = m[i] - m[j]; return np.concatenate([np.hypot(d[:, 0], d[:, 1]), d[:, 2]])
def shares(shape):
    """Which moves each arrow makes: the shares of the segments, as the builder numbers them."""
    return frozenset((p[0], p[1]) for p in shape['pistons'])
def icc(m):
    m = m - m.mean(); n, k = m.shape; b = k * m.mean(1).var(ddof=1); w = ((m - m.mean(1, keepdims=True)) ** 2).sum() / (n * (k - 1)); return (b - w) / (b + (k - 1) * w)
def get(g, mix, seeds=4, starts_=12):
    raw = lambda s: f'{OUT}/scrambled/{g}_{s}_raw.flyer' if g in NEW else flyer(g, s)
    return run('basin', [([g, s, k, mix], g, raw(s), ['--phases', f'{mix}:0.6:0.6 16000:0.15:0', '--growth', '1.6,1.6', '--seed', 100 * k + s]) for s in range(1, starts_ + 1) for k in range(1, seeds + 1) if os.path.exists(raw(s))], slim=lambda r: dict(begin=r['begin'], end=r['end'], shape=r['shapes'][2], first=r['shapes'][0]))
if __name__ == '__main__':
    mix = int(sys.argv[1])
    for g in sys.argv[2:]:
        d = {}; [d.setdefault(r['key'][1], []).append(r) for r in get(g, mix) if 'end' in r]; d = {s: v for s, v in d.items() if len(v) == 4}; ids = list(d)
        w = np.array([[weight(r['end']) for r in d[s]] for s in ids]); rng = np.random.default_rng(1); luck = np.quantile([icc(rng.permutation(w.ravel()).reshape(w.shape)) for _ in range(1000)], .95)
        f = np.array([[far(r['shape']) for r in d[s]] for s in ids]); one = lambda a, b: np.sqrt(((a - b) ** 2).mean())
        same = [one(f[i, a], f[i, b]) for i in range(len(ids)) for a in range(4) for b in range(a)]; other = [one(f[i, a], f[j, b]) for i in range(len(ids)) for j in range(i) for a in range(4) for b in range(4)]
        sh = [[shares(r['shape']) for r in d[s]] for s in ids]; like = lambda a, b: len(a & b) / len(a | b)
        ss = [like(sh[i][a], sh[i][b]) for i in range(len(ids)) for a in range(4) for b in range(a)]; so = [like(sh[i][a], sh[j][b]) for i in range(len(ids)) for j in range(i) for a in range(4) for b in range(4)]
        print(f'{g:7} mixed {mix:6}: weight {w.mean():.2f}, belongs to the start {icc(w):+.2f} (luck up to {luck:+.2f}) | places differ by {np.mean(same):.2f} from one start, {np.mean(other):.2f} from two | same shares of the moves {np.mean(ss):.0%}, {np.mean(so):.0%}', flush=True)
