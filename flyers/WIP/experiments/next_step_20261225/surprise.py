"""Do unusual joints tell how a flyer ends? surprise.py FINISHED.jsonl
The shape of a joint: the pistons of one arrow, up to moving, turning and mirroring. How unusual a shape is, is learned from the finished flyers of the other graphs of all speeds (`others`) or from other flyers of the same graph (`own`)."""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from shapes import *
from choices import inside
from hidden import guess
rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies']]; G = np.array([r['text'] for r in rows]); graphs = list(dict.fromkeys(G))
def of(r, when):
    kinds = collections.defaultdict(set)
    for v, k, s in t.graphs.parse(r['text'])[1]: kinds[v, s].add(k)
    return [('+'.join(sorted(kinds[k])), len(j), j) for k, j in joints(dict(last=r[when])).items()]
E, L = ([of(r, w) for r in rows] for w in ('early', 'last')); y, W = (inside(np.array([end(r[w]['loads']) for r in rows])[:, None], G)[:, 0] for w in ('last', 'early'))
def odd(learn, test):
    """Bits of surprise, over the joints of each flyer."""
    n = collections.Counter(j for f in learn for j in f); all_ = collections.Counter(j[:2] for f in learn for j in f); kinds = collections.Counter(j[:2] for j in n)
    return [sum(-np.log2((n[j] + .5) / (all_[j[:2]] + .5 * (kinds[j[:2]] + 1))) for j in f) for f in test]
for name, src in (('after round 3', E), ('at the end', L)):
    a, b = np.zeros(len(rows)), np.zeros(len(rows))
    for g in graphs:
        i = np.where(G == g)[0]; a[i] = odd([L[k] for k in np.where(G != g)[0]], [src[k] for k in i])
        for f in range(10): p = i[np.arange(len(i)) % 10 == f]; b[p] = odd([L[k] for k in i if k not in set(p)], [src[k] for k in p])
    a, b = (inside(x[:, None], G)[:, 0] for x in (a, b)); per = lambda x, z: ' '.join(f'{np.corrcoef(x[G == g], z[G == g])[0, 1]:+.2f}' for g in graphs) + f' = {np.mean([np.corrcoef(x[G == g], z[G == g])[0, 1] for g in graphs]):+.2f}'
    w = W if src is E else y; rest = y - w * np.array([np.mean((w * y)[G == g]) for g in G])
    print(f'{name}: how unusual its joints are, with the end weight: others {per(a, y)} | own {per(b, y)}')
    if src is E:
        print(f'   beside the weight: others {per(a, rest)} | own {per(b, rest)}   (luck 0.10 per graph, 0.04 in the mean)')
        print('   left out: weight', ' '.join(f'{guess(W[G == g][:, None], y[G == g]):+.2f}' for g in graphs), '| with unusual joints', ' '.join(f'{guess(np.c_[W, a, b][G == g], y[G == g]):+.2f}' for g in graphs))
print('moves in a row', [next(r['moves'] for r in rows if r['text'] == g) for g in graphs])
