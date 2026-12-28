"""The pictures of why_big/REPORT.md, from all tries of again.py and joints.py. Nothing is left out: every try that became whole is in, and the report says how many did not."""
from again import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Segoe UI'; INK, SOFT, GRID = '#191919', '#666666', '#ececec'; COLD, WARM, HOT, GREY = '#257de0', '#f47230', '#8a3ffc', '#9a9a9a'
CORE, N3, N4 = 'out/again_core', 'out/again_n3', 'out/again_n4'; name = {CORE: 'N4 core, 9 segments', N3: 'N3, 13 segments', N4: 'N4, 20 segments'}; size = {CORE: 9, N3: 13, N4: 20}
def box(ax, title, x, y):
    ax.set_title(title, loc='left', fontsize=12, color=INK); ax.set_xlabel(x, color=SOFT, fontsize=10.5); ax.set_ylabel(y, color=SOFT, fontsize=10.5); ax.grid(axis='y', color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0, colors=SOFT)
    for s in ax.spines.values(): s.set_visible(False)
def save(fig, file, title, sub):
    fig.text(.012, .955, title, fontsize=15, color=INK, weight='bold', va='center'); fig.text(.012, .895, sub, fontsize=10.5, color=SOFT, va='center'); fig.savefig(f'why_big/{file}.png', facecolor='white'); plt.close(fig)
def m(folder, config):
    p, lost = table(folder, config); return (*slope(p), len(p), lost) if len(p) > 2 else None
def line(ax, xs, folder, configs, k, color, label, **more):
    v = [(x, r) for x, c in zip(xs, configs) if (r := m(folder, c))]; e = {2: 3, 0: 1}.get(k); ax.errorbar([x for x, _ in v], [r[k] for _, r in v], [r[e] for _, r in v], color=color, lw=2, marker='o', ms=6, capsize=0, elinewidth=1.2, label=label, **more)
sizes = {CORE: [0, 1, 2, 3, 4, 5, 6, 7, 9], N3: [0, 1, 2, 4, 6, 8, 10, 13], N4: [0, 2, 5, 10, 20]}; budget = {CORE: 16000, N3: 16000, N4: 30000}
# 1 cold or warm
fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), dpi=120)
for ax, f in zip(axes, sizes):
    for h, c, l in (('0', COLD, 'no heat'), ('0.05', '#7db4ee', 'heat 0.05'), ('0.2', WARM, 'heat 0.2')) + (() if f == N4 else (('0.4', HOT, 'heat 0.4'),)): line(ax, sizes[f], f, [f'{k},{h},{budget[f]},all' for k in sizes[f]], 2, c, l)
    ax.set_xticks(sizes[f]);     ax.axhline(0, color=SOFT, lw=1); box(ax, name[f], 'segments made anew at once', 'change of weight (down is lighter)' if f == CORE else '')
axes[0].legend(frameon=False, fontsize=10, labelcolor=SOFT); fig.subplots_adjust(.055, .11, .99, .8, .16)
save(fig, '1_size', 'Big changes are bad when the repair is cold. Heat takes much of that away', 'A finished flyer, some segments out and in again, then 16,000 placements (30,000 for 20 segments). Bars: standard error over the flyers. 0 = no segment out, only heated.')
# 2 the debt
fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), dpi=120)
for ax, f, mid, h in ((axes[0], CORE, 4, '0.2'), (axes[1], N3, 4, '0.1'), (axes[2], N4, 10, '0.2')):
    n = size[f]; steps = [30000, 120000] if f == N4 else [1000, 4000, 16000, 64000]
    for k, c, l in ((0, COLD, 'nothing anew'), (mid, WARM, f'{mid} segments anew'), (n, GREY, 'all anew')): line(ax, steps, f, [f'{k},{h},{a},all' for a in steps], 2, c, l)
    ax.axhline(0, color=SOFT, lw=1); ax.set_xscale('log'); box(ax, f'{name[f]}, heat {h}', 'placements to repair it', 'change of weight (down is lighter)' if f == CORE else ''); ax.set_xticks(steps, [f'{a:,}' for a in steps]); ax.minorticks_off()
[ax.legend(frameon=False, fontsize=10, labelcolor=SOFT) for ax in axes]; fig.subplots_adjust(.05, .11, .99, .8, .14)
save(fig, '2_debt', 'A big change first makes a debt, and paying it back takes about as long as a whole build', 'The same flyers, with more and more placements for the repair. The lines come together; the large flyer needs the longest and is not quite there.')
# 3 memory
fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), dpi=120)
for ax, (h, t) in zip(axes, (('0', 'no heat'), ('0.4', 'heat 0.4'))):
    p, _ = table(CORE, f'0,{h},{"16000" if h == "0" else "64000"},all'); x, y = [q[1] for q in p], [q[2] for q in p]; r = slope(p); ax.scatter(x, y, s=34, color=COLD if h == '0' else HOT, alpha=.65, lw=0); ax.plot([21.6, 23.7], [21.6, 23.7], color=SOFT, lw=1); at = np.array([min(x), max(x)]); ax.plot(at, np.polyval(np.polyfit(x, y, 1), at), color=INK, lw=2)
    ax.set_xlim(21.4, 23.8); ax.set_ylim(21.2, 23.8); box(ax, f'{t}, {"16,000" if h == "0" else "64,000"} placements: memory {r[0]:.2f}', 'weight before', 'weight after' if h == '0' else '')
xs = [0, .05, .1, .2, .4]; line(axes[2], xs, CORE, [f'0,{h},16000,all' for h in ('0', '0.05', '0.1', '0.2', '0.4')], 0, COLD, 'N4 core'); line(axes[2], xs, N3, [f'0,{h},16000,all' for h in ('0', '0.05', '0.1', '0.2', '0.4')], 0, WARM, 'N3'); axes[2].axhline(0, color=SOFT, lw=1); box(axes[2], 'memory against heat, 16,000 placements', 'heat', ''); axes[2].legend(frameon=False, fontsize=10, labelcolor=SOFT)
fig.subplots_adjust(.045, .11, .99, .8, .14); save(fig, '3_memory', 'Heavy flyers are not caught in a deep hole: with heat they slowly forget that they were heavy', 'No segment is taken out here. Memory 1 = a heavy flyer stays as heavy beside the others as it was, 0 = it does not matter how heavy it was. Left and middle: N4 core, every dot is one try.')
# 4 how much is loose
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=120); near = lambda f: [json.loads(l) for l in open(f + '/near.jsonl')]; key = lambda r: (r['heat'], r['steps'], r['part'], r['anew'])
def free(ax, f, k, color, label):
    rs = [r for r in near(f) if key(r) == k and r['end']]; pts = []
    for h in sorted({r['hops'] for r in rs}): r = [x for x in rs if x['hops'] == h]; g = slope([(x['start'], weight(x['begin']), weight(x['end'])) for x in r]); pts.append((100 if h == 'all' else 100 * np.mean([x['free'] for x in r]) / size[f], g[2], g[3]))
    pts.sort(); ax.errorbar([p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts], color=color, lw=2, marker='o', ms=6, elinewidth=1.2, label=label)
free(axes[0], CORE, ('0.2', '16000', '1', '0'), COLD, 'N4 core, 9 segments, heat 0.2'); free(axes[0], N3, ('0.05', '64000', '1', '0'), WARM, 'N3, 13 segments, heat 0.05'); free(axes[0], N4, ('0.05', '30000', '1', '0'), HOT, 'N4, 20 segments, heat 0.05'); free(axes[1], CORE, ('0.2', '16000', '3', '1'), COLD, 'N4 core')
box(axes[0], 'nothing taken out', 'share of the segments that may move, %', 'change of weight (down is lighter)'); box(axes[1], 'N4 core, 3 segments made anew', 'share of the segments that may move, %', '')
for ax in axes: ax.axhline(0, color=SOFT, lw=1); ax.set_xlim(0, 104)
axes[0].legend(frameon=False, fontsize=10, labelcolor=SOFT); fig.subplots_adjust(.055, .11, .99, .8, .12)
save(fig, '4_loose', 'The more of the flyer may move along, the more it gains', 'Around a random segment only what is near may move, the rest is nailed down; the same number of placements for every dot. Bars: standard error over the flyers.')
# 4b turns
T = [json.loads(l) for l in open(CORE + '/turns.jsonl')]; T = [r for r in T if r['steps'] == 128000]; fig, ax = plt.subplots(figsize=(9.5, 5), dpi=120); ways = [('8,1', '8 turns, each time\na small part\n(about 4 of 9)'), ('8,2', '8 turns, each time\na larger part\n(5 to 6 of 9)'), ('8,all', '8 turns, each time\neverything'), ('1,all', '1 slow turn,\neverything')]; by = {}
for i, (w, l) in enumerate(ways): g = slope([(r['start'], weight(r['begin']), weight(r['end'])) for r in T if r['way'] == w]); ax.bar(i, g[2], .55, color=[WARM, WARM, COLD, COLD][i]); ax.errorbar(i, g[2], g[3], color=INK, lw=1.2); ax.text(i + .08, g[2] / 2, f'{g[2]:+.2f}', color='white', fontsize=12, weight='bold', ha='left'); by[w] = {s: np.mean([weight(r['end']) for r in T if r['way'] == w and r['start'] == s]) for s in {r['start'] for r in T}}
for a, b in (('8,1', '8,all'), ('8,2', '8,all'), ('8,all', '1,all')): d = np.array([by[a][s] - by[b][s] for s in by[a]]); print(f'turns: {a} against {b}, the same flyers: {d.mean():+.2f} +- {d.std(ddof=1) / len(d) ** .5:.2f}')
ax.axhline(0, color=SOFT, lw=1); ax.set_xticks(range(4), [l for _, l in ways]); box(ax, '', '', 'change of weight (down is lighter)'); fig.subplots_adjust(.09, .17, .99, .82); save(fig, '5_turns', 'Loosening small parts one after another is not the same as loosening everything', 'N4 core, 24 flyers, 2 tries each, always 128,000 placements in all, heat 0.2.')
# 5 one bad part?
import subprocess as sp
said = sp.run([sys.executable, 'parts.py', CORE, '5'], capture_output=True, text=True).stdout; sd = [float(x) for x in re.findall(r'(?:one try|which flyer|same for all|this flyer) (\d\.\d+)', said)]; rep = re.findall(r'^(all|heaviest quarter|lightest quarter): best part in one try (\S+), the same part in the other tries (\S+), any part (\S+);', said, re.M)
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=120, width_ratios=[1, 1.25]); lab = ['luck of one try', 'which flyer', 'which part\n(same for all flyers)', 'a bad part of\nthis flyer']
axes[0].barh(lab[::-1], sd[::-1], color=[WARM, GREY, GREY, COLD], height=.6); [axes[0].text(v + .01, i, f'{v:.2f}', va='center', color=INK) for i, v in enumerate(sd[::-1])]; box(axes[0], 'where the differences in gain come from', 'spread (standard deviation of the weight)', ''); axes[0].grid(False); axes[0].set_xlim(0, .65)
for i, (n, a, b, c) in enumerate(rep):
    for j, (v, col, l) in enumerate(((a, GREY, 'best part in one try'), (b, WARM, 'the same part in the other tries'), (c, COLD, 'any part'))): v = float(v); axes[1].bar(i + (j - 1) * .27, v, .24, color=col, label=l if i == 0 else None); axes[1].text(i + (j - 1) * .27, v + (.03 if v > 0 else -.03), f'{v:+.2f}', ha='center', va='bottom' if v > 0 else 'top', fontsize=9.5, color=INK)
axes[1].axhline(0, color=SOFT, lw=1); axes[1].set_xticks(range(3), [r[0] + (' of the flyers' if r[0] != 'all' else ' flyers') for r in rep]); box(axes[1], 'does the best part repeat?', '', 'change of weight (down is lighter)'); axes[1].set_ylim(-1.5, .5); axes[1].legend(frameon=False, fontsize=10, labelcolor=SOFT, loc='lower right')
fig.subplots_adjust(.13, .11, .99, .8, .16); save(fig, '6_parts', 'There is hardly any "one bad part"', 'N4 core: 16 connected parts of 3 segments, each made anew 5 times in all 24 flyers (heat 0.2, the rest may move along).')
# 6 joints
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=120); rs = [json.loads(l) for l in open(CORE + '/joints.jsonl')]; xs = [0, .05, .1, .2, .4]; J = {h: [r for r in rs if r['config'] == f'0,{h:g},16000,all'] for h in xs}; total = len(rs[0]['moved']); many = lambda r: sum(v > 1 for v in r['moved'])
rng = np.random.default_rng(1)
for i, h in enumerate(xs): v = [many(r) for r in J[h]]; axes[0].scatter(i + rng.uniform(-.2, .2, len(v)), np.array(v) + rng.uniform(-.25, .25, len(v)), s=16, color=COLD, alpha=.4, lw=0); axes[0].plot([i - .3, i + .3], [np.mean(v)] * 2, color=INK, lw=2.5)
axes[0].set_xticks(range(5), [f'{h:g}' for h in xs]); box(axes[0], f'joints that moved more than 1 block, of {total}', 'heat', ''); axes[0].set_ylim(-.6, total + .6)
for h, c in ((.05, '#7db4ee'), (.1, COLD), (.2, WARM), (.4, HOT)): axes[1].scatter([many(r) + rng.uniform(-.25, .25) for r in J[h]], [weight(r['end']) - weight(r['begin']) for r in J[h]], s=22, color=c, alpha=.6, lw=0, label=f'heat {h:g}')
axes[1].axhline(0, color=SOFT, lw=1); box(axes[1], 'more joints moved, more gain?', f'joints that moved more than 1 block, of {total}', 'change of weight (down is lighter)'); axes[1].legend(frameon=False, fontsize=10, labelcolor=SOFT)
fig.subplots_adjust(.04, .11, .99, .8, .12); save(fig, '7_joints', 'Without taking anything out, heat moves the joints of the whole flyer a little', 'N4 core, nothing anew, 16,000 placements. Every dot is one try, black lines are means.')
