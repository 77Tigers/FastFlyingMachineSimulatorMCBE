"""Draws what machine.py finds: machine_picture.py OUT.jsonl PICTURE.png"""
import collections, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from machine import ROUNDS, states
INK, SOFT = '#191919', '#666666'
found, pls = states(sys.argv[1]); of = {(at, s): k for at, g in found.items() for k, x in enumerate(g) for s in x[0]}
good = lambda c: c[0] / sum(c)
ramp = LinearSegmentedColormap.from_list('blue', ['#cce3fd', '#84b9f3', '#338ced', '#1757ac', '#0e3d7e'])
fig, ax = plt.subplots(figsize=(12, 6.6), dpi=130); plt.rcParams['font.family'] = 'Segoe UI'
place, column = {}, {at: i + 1 for i, at in enumerate(ROUNDS)}
for at, groups in found.items():
    rows = [100 * good(c) for _, c in groups]
    for k in range(len(rows) - 2, -1, -1): rows[k] = max(rows[k], rows[k + 1] + 12)  # lightest on top, room between them
    for k in range(len(rows)): place[at, k] = column[at], rows[k]
total = sum(len(x[0]) for x in found[ROUNDS[0]]); start = 0, 45
def line(a, b, n): ax.plot([a[0], b[0]], [a[1], b[1]], color='#b8b8b8', lw=.8 + .75 * n, solid_capstyle='round', zorder=1, alpha=.75)
for k, (s, _) in enumerate(found[ROUNDS[0]]): line(start, place[ROUNDS[0], k], len(s))
for a, b in zip(ROUNDS, ROUNDS[1:]):
    for (i, j), n in collections.Counter((of[a, s], of[b, s]) for x, s in of if x == a and (b, s) in of).items(): line(place[a, i], place[b, j], n)
def node(at, n, share, words):
    ax.scatter(*at, s=260 + 75 * n, color=ramp(share), edgecolor='white', lw=2, zorder=3)
    ax.text(*at, str(n), ha='center', va='center', fontsize=10, color='white' if share > .3 else INK, zorder=4)
    ax.text(at[0] + .16, at[1], words, ha='left', va='center', fontsize=9.5, color=INK, zorder=4, bbox=dict(fc='white', ec='none', pad=1, alpha=.8))
every = [sum(c[i] for _, c in found[ROUNDS[0]]) for i in range(len(pls))]
node(start, total, good(every), f'{good(every):.0%}')
for at, groups in found.items():
    for k, (s, c) in enumerate(groups): node(place[at, k], len(s), good(c), f'{good(c):.0%}' + (f'\nPL{pls[2]}: {c[2] / sum(c):.0%}' if len(pls) > 2 and c[2] > .05 * sum(c) else ''))
ax.set_xticks([0, *column.values()], ['start', *(f'after round {r} of 8' for r in ROUNDS)], fontsize=11, color=SOFT); ax.tick_params(length=0); ax.set_yticks([])
ax.set_xlim(-.35, len(ROUNDS) + .55); ax.set_ylim(min(y for _, y in place.values()) - 9, max(y for _, y in place.values()) + 9)
for s in ax.spines.values(): s.set_visible(False)
ax.set_title(f'States of one graph: flyers with the same future are one dot\n', loc='left', fontsize=15, color=INK, fontweight='bold')
ax.text(0, 1.015, f'Next to each dot: the chance to end at PL{pls[0]}, the lightest that this graph gave here. In the dot: how many of the {total} flyers are in that state. Thicker line: more flyers went that way.', transform=ax.transAxes, fontsize=10, color=SOFT)
fig.tight_layout(); fig.savefig(sys.argv[2])
