"""Chart of old against new search from nothing (`duel.sh`): course.py OUT.png FOLDER MINUTES"""
import sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
SHOW = [('3/11', '2.73 bps'), ('4/13', '3.08 bps'), ('4/14', '2.86 bps'), ('5/16', '3.13 bps')]; folder, M = sys.argv[2], float(sys.argv[3])
fig, axes = plt.subplots(1, 4, figsize=(10, 3.6), dpi=150)
for ax, (speed, bps) in zip(axes, SHOW):
    lowest = {}
    for name, colour in (('old', '#f47230'), ('new', '#257de0')):
        said = [l.split() for l in open(f"{folder}/duel_{name}_{speed.replace('/', '_')}_22.txt") if 'min left' in l and not l.startswith('memory')]; x = [M - float(w[0]) for w in said]; y = [float(w[4]) for w in said]
        ax.step(x + [M], y + [y[-1]], where='post', lw=2, color=colour, label=f'{name} search'); lowest[name] = y[-1]; print(speed, name, y[-1], f'{x[-1]:.0f} min')
    for y, side in zip(sorted(lowest.values()), ('top', 'bottom')): ax.annotate(f'{y:.1f}', (M, y), xytext=(4, 0), textcoords='offset points', color='#333', va=side, fontsize=9)
    ax.set(title=f'{speed}, {bps}', xlabel='minutes', xlim=(0, M)); ax.yaxis.set_major_locator(MaxNLocator(integer=True)); ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', color='#eee')
axes[0].set_ylabel('level of the lightest flyer so far'); fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center', ncol=2, frameon=False); fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(sys.argv[1])
