"""Chart of searches from nothing: the lightest flyer after so many minutes. course.py OUT.png NAME=LOG.. ; those called `old` are drawn apart."""
import json, sys
sys.path.append('../../../../tools'); import next_step
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150); first = set()
for arg in sys.argv[2:]:
    name, log = arg.split('=', 1); new = name != 'old'; R = [r for r in map(json.loads, open(log)) if r['loads'] and r.get('flyer')]
    at = lambda r: int(r['flyer'].split('_')[1].split('.')[0]) / 100 + r['seconds']  # the files are called after when their build began
    begin = min(int(r['flyer'].split('_')[1].split('.')[0]) / 100 - r.get('thinking', 0) for r in R); x, y = [], []
    if len(name.split('@')) > 1: begin -= 60 * float(name.split('@')[1]); name = name.split('@')[0]; new = name != 'old'  # so many minutes of walks before the first build
    for r in sorted(R, key=at):
        l = next_step.level(r['loads'])
        if not y or l < y[-1]: x.append((at(r) - begin) / 60); y.append(l)
    print(name, log, [f'{a:.0f} min {b:.2f}' for a, b in zip(x, y)][-5:]); x.append(20); y.append(y[-1])
    ax.step(x, y, where='post', lw=2, color='#257de0' if new else '#f47230', label=None if new in first else 'searches of tonight' if new else 'search of yesterday'); first.add(new)
ax.set(xlabel='minutes of search', ylabel='level of the lightest flyer so far', xlim=(0, 20), ylim=(13.5, 22)); ax.axhline(13.875, color='#888', lw=1, ls='--'); ax.text(.2, 13.95, 'record, 13.88', color='#555', va='bottom')
ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', color='#eee'); ax.legend(frameon=False); fig.tight_layout(); fig.savefig(sys.argv[1])
