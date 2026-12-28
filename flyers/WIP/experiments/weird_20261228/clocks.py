"""Draws why N2 and N4 are special (clocks.png): all start times of a cycle as a clock, and those that a chain of full pushes comes along."""
import math, os
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); INK, SOFT, ON, OFF = '#1f1f1e', '#6b6a66', '#2a78d6', '#ffffff'
fig, axes = plt.subplots(1, 4, figsize=(13, 4.3), facecolor='#fcfcfb')
for ax, (m, pl) in zip(axes, ((2, '2.5 bps'), (3, '3 bps'), (4, '3.33 bps'), (5, '3.57 bps'))):
    n = m + 2; at = lambda k, r=1: (r * math.sin(2 * math.pi * k / n), r * math.cos(2 * math.pi * k / n)); order = [0]
    while (k := (order[-1] - 2) % n) != 0: order.append(k)
    ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-2.05, 2.05); ax.set_ylim(-2.05, 2.05)
    for a, b in zip(order, order[1:]):
        (x, y), (u, v) = at(a), at(b); ax.annotate('', (u, v), (x, y), arrowprops=dict(arrowstyle='-|>', color=ON, lw=2, shrinkA=15, shrinkB=15))
    for k in range(n):
        x, y = at(k); has = k in order; ax.scatter([x], [y], s=400, color=ON if has else OFF, edgecolor=ON if has else SOFT, linewidth=2, linestyle='-' if has else '--', zorder=3)
        ax.text(x, y, 'root' if k == 0 else str(order.index(k)) if has else '?', ha='center', va='center', color='#ffffff' if has else INK, fontsize=8 if k == 0 else 11, zorder=4)
        u, v = at(k, 1.62); need = 1 <= k <= m; ax.text(u, v, f'{2 * k}' + (f'\npulls {k}' if need else ''), ha='center', va='center', color=INK if need else SOFT, fontsize=9)
    ax.set_title(f'N{m}, {pl}: ' + ('all start times' if len(order) == n else 'only half of them'), color=INK, fontsize=11)
fig.suptitle('Which start times does one push chain have?  Each segment starts 4 ticks before its pusher. "2, pulls 1" = who starts 2 ticks after the root can pull its first move. Numbers in circles: place in the chain.', color=SOFT, fontsize=9.5, y=.1)
fig.savefig(os.path.join(HERE, 'clocks.png'), dpi=130, bbox_inches='tight', facecolor=fig.get_facecolor())
