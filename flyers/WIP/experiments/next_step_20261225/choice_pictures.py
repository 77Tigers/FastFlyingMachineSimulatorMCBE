"""Flyers of one graph that weigh the same at the end and are as different as possible in one choice: choice_pictures.py FINISHED.jsonl GRAPH.t OUT.png"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end
from choices import ALL, flyer
plt.rcParams['font.family'] = 'Segoe UI'; INK, SOFT, BLUE, ORANGE = '#191919', '#666666', '#257de0', '#f47230'
SHOW = [('handed', 'Pushes go both ways round', 'Pushes all go the same way round'), ('drawn_out', 'Compact', 'Drawn out in one line'), ('pull_push_apart', 'Pull partners as near as push partners', 'Pull partners far, push partners near'), ('strangers_touch', 'Few strangers touch', 'Many strangers touch')]
text = open(sys.argv[2]).read(); rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies'] and r['text'].split() == text.split()]
f = [flyer(r, 'last') for r in rows]; pl = np.array([max(r['last']['loads']) for r in rows]); w = np.array([end(r['last']['loads']) for r in rows]); usual = np.bincount(pl).argmax(); some = np.flatnonzero((pl == usual) & (abs(w - np.median(w[pl == usual])) < .8))
fig, axes = plt.subplots(2, len(SHOW), figsize=(15, 8.2), dpi=120)
for col, (name, low, high) in enumerate(SHOW):
    fun = next(x for x in ALL if x.__name__ == name); v = np.array([fun(f[i]) for i in some])
    for row, (i, words) in enumerate(((some[v.argmin()], low), (some[v.argmax()], high))):
        ax, g = axes[row, col], f[i]; lanes = {}
        for y, z, x in g.solid: lanes[y, z] = lanes.get((y, z), 0) + 1
        middle = np.mean(list(lanes), 0)
        for (y, z), n in lanes.items(): ax.add_patch(plt.Rectangle((z - middle[1] - .47, y - middle[0] - .47), .94, .94, color='#ececec', lw=0))
        for v_, k, s in sorted(g.kinds):
            a, b = g.middle[s, [1, 0]] - middle[::-1], g.middle[v_, [1, 0]] - middle[::-1]; push = k == 'push'
            ax.annotate('', b, a, arrowprops=dict(arrowstyle='-|>', color=BLUE if push else ORANGE, lw=1.9 if push else 1, ls='-' if push else (0, (3, 2)), shrinkA=5, shrinkB=5, mutation_scale=11 if push else 8, alpha=1 if push else .8))
        ax.scatter(g.middle[:, 1] - middle[1], g.middle[:, 0] - middle[0], s=46, color=INK, edgecolor='white', lw=1.5, zorder=5)
        ax.set_title(words, fontsize=11, color=INK, loc='left')
        r = 7.2; ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_aspect('equal'); ax.axis('off')
fig.suptitle(f'Eight flyers of the same graph with the same weight (PL{usual}), seen from the front', x=.01, ha='left', fontsize=16, fontweight='bold', color=INK)
fig.text(.01, .925, 'Top and bottom are the two ends of one choice. Dot: middle of a segment. Blue: pushes. Orange, dashed: pulls. Grey: lanes with blocks.', fontsize=11, color=SOFT)
fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(sys.argv[3]); print(usual, len(some), len(rows))
