"""Flyers with well known futures (machine.py run, 8 ends each): how much is settled when, how much of that can be read from the flyer, and what is different between flyers that look the same and end differently.
    futures.py MACHINE.jsonl LIGHTEST.jsonl [PICTURE.png]    (LIGHTEST from lightest_so_far.py: a build ends with the lightest flyer that it saw, so that counts and not only the flyer of the moment)"""
import collections, os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end, settled
from choices import ALL, flyer
from hidden import guess
rows = t.graphs.rows_of(sys.argv[1]); text = next(r['text'] for r in rows if r['text']); ends, blocks = collections.defaultdict(list), {}
for r in rows:
    if r['loads']: ends[r['at'], r['seed']].append(end(r['loads']))
    if r['blocks']: blocks[r['at'], r['seed']] = r['blocks']
names = [x.__name__ for x in ALL]; seen = {}; light = {(r['at'], r['seed']): end(r['lightest']) for r in t.graphs.rows_of(sys.argv[2])}
for at in (1, 2, 3, 5):
    s = sorted(s for a, s in ends if a == at and len(ends[a, s]) == 8 and (a, s) in blocks and (a, s) in light); f = [flyer(dict(now=blocks[at, k], text=text), 'now') for k in s]
    y = np.array([np.mean(ends[at, k]) for k in s]); b, w = settled([[[e] for e in ends[at, k]] for k in s]); sure = max(0, b) / (max(0, b) + w / 8)
    W = np.array([light[at, k] for k in s]); X = np.array([[fun(x) for fun in ALL] for x in f]); seen[at] = s, X, y, W
    print(f'round {at}: {len(s)} flyers, {max(0, b) / (max(0, b) + w):.0%} is settled; the futures are known to {np.sqrt(sure):.2f}; read from it: lightest weight so far {guess(W[:, None], y):+.2f}, weight and straight {guess(np.c_[W, X[:, names.index("straight")]], y):+.2f}, weight and all {guess(np.c_[W, X], y):+.2f}')
    z = lambda v: (v - v.mean(0)) / np.maximum(v.std(0), 1e-9); rest = z(y) - np.mean(z(y) * z(W)) * z(W); r = z(X).T @ rest / len(y) / rest.std(); top = np.argsort(-abs(r))[:5]
    print('   beside the weight, the future goes most with:', ', '.join(f'{names[k]} {r[k]:+.2f}' for k in top), f'(luck gives {1 / np.sqrt(len(y)):.2f}, the best of {len(names)} by luck about {2.1 / np.sqrt(len(y)):.2f})')
s, X, y, W = seen[3]; Z = (np.c_[W, X] - np.c_[W, X].mean(0)) / np.maximum(np.c_[W, X].std(0), 1e-9); D = np.sqrt(((Z[:, None] - Z[None]) ** 2).mean(-1)); i, j = np.triu_indices(len(s), 1)
near = np.argsort(D[i, j])[:len(s)]; print(f'round 3: two flyers differ in their future by {np.mean(abs(y[i] - y[j])):.2f}, those {len(near)} pairs that look most alike by {np.mean(abs(y[i] - y[j])[near]):.2f}')
order = near[np.argsort(-abs(y[i] - y[j])[near])[:4]]; print('   alike but different: ' + '; '.join(f'{s[i[k]]} and {s[j[k]]}: {y[i[k]]:.2f} and {y[j[k]]:.2f}' for k in order))
stay = {at: [np.corrcoef(seen[at][1][[seen[at][0].index(q) for q in both], k], seen[5][1][[seen[5][0].index(q) for q in both], k])[0, 1] for k in range(len(names))] for at in (1, 2, 3) for both in [[q for q in seen[at][0] if q in seen[5][0]]]}
print('how much of it is there after round 1, 2, 3 (against round 5):'); [print(f'   {names[k]:20}', ' '.join(f'{stay[at][k]:+.2f}' for at in (1, 2, 3))) for k in np.argsort([-stay[2][k] for k in range(len(names))])]
if len(sys.argv) > 3:
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams['font.family'] = 'Segoe UI'; k = names.index('drawn_out'); last = dict(zip(seen[5][0], seen[5][1][:, k].argsort().argsort() / (len(seen[5][0]) - 1)))
    fig, axes = plt.subplots(1, 4, figsize=(15, 5.4), dpi=120, sharey=True, sharex=True); ramp = LinearSegmentedColormap.from_list('b', ['#9dc8f7', '#338ced', '#0e3d7e'])
    for ax, at in zip(axes, (1, 2, 3, 5)):
        s, X, y, W = seen[at]; keep = [q for q in range(len(s)) if s[q] in last]
        ax.scatter(X[keep, k], y[keep], s=70, c=[last[s[q]] for q in keep], cmap=ramp, vmin=0, vmax=1, edgecolor='white', lw=1.2, zorder=3)
        ax.set_title(f'after round {at} of 8', loc='left', fontsize=12, color='#191919'); ax.grid(axis='y', color='#ececec', zorder=0); ax.tick_params(length=0, colors='#666666')
        for e in ax.spines.values(): e.set_visible(False)
        ax.set_xlabel('compact  →  drawn out', color='#666666', fontsize=11)
    axes[0].invert_yaxis(); axes[0].set_ylabel('how heavy it will end (up is lighter)', color='#666666', fontsize=11)
    fig.suptitle('Better and different: every dot is one flyer', x=.01, ha='left', fontsize=16, fontweight='bold'); fig.text(.01, .885, 'Height: the middle of 8 futures. Across: its shape at that moment. Colour: its shape after round 5, dark is drawn out. Where the colours lie sorted from left to right, the shape is chosen already.', fontsize=10.5, color='#666666')
    fig.tight_layout(rect=(0, 0, 1, .88)); fig.savefig(sys.argv[3])
