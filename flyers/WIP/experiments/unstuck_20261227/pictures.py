"""The pictures of report/REPORT.md, from everything in out/*.jsonl. Nothing is left out but tries that gave no flyer; the report says how many.   pictures.py [NUMBER..]"""
import sys; import lab, sched, basin, zone, crystal; from basin import *; from long import size
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.colors import LinearSegmentedColormap
plt.rcParams['font.family'] = 'Segoe UI'; INK, SOFT, GRID = '#191919', '#666666', '#ececec'; BLUE, ORANGE, PURPLE, GREY = '#257de0', '#f47230', '#8a3ffc', '#9a9a9a'
NAME = dict(core='N4 core, 9 segments', n3='N3, 13 segments', n4='N4, 20 segments', machine='N4, 15 segments', loop5='N3 ring, 5', n2='N2, 7', n5='N5, 24'); THREE = ('core', 'n3', 'n4')
def box(ax, title='', x='', y=''):
    ax.set_title(title, loc='left', fontsize=12, color=INK); ax.set_xlabel(x, color=SOFT, fontsize=10.5); ax.set_ylabel(y, color=SOFT, fontsize=10.5); ax.grid(axis='y', color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0, colors=SOFT); [s.set_visible(False) for s in ax.spines.values()]
def save(fig, file, title, sub, top=.8, left=.06, wspace=.16, bottom=.12):
    fig.subplots_adjust(left, bottom, .985, top, wspace); fig.text(.012, .955, title, fontsize=15, color=INK, weight='bold', va='center'); fig.text(.012, .89, sub, fontsize=10.5, color=SOFT, va='center'); fig.savefig(f'{HERE}/report/{file}.png', facecolor='white'); plt.close(fig)
def bars(ax, xs, vs, color, label=None, **k): v = [err(x) for x in vs]; ax.errorbar(xs, [a for a, _ in v], [b for _, b in v], color=color, marker='o', ms=7, elinewidth=1.4, label=label, **{'lw': 2, **k})
legend = lambda ax, **k: ax.legend(frameon=False, fontsize=10, labelcolor=SOFT, **k)
def one():
    fig, axes = plt.subplots(1, 3, figsize=(14, 5), dpi=120, sharey=True)
    for ax, g in zip(axes, THREE):
        for h, c in (('0', BLUE), ('0.05', ORANGE)):
            r = [x for x in rows('flat') if x['key'][0] == g and x['key'][2] == h and 'trace' in x]; far_ = np.array([[np.linalg.norm(moved(x['shapes'][0], t['shape']), axis=1).mean() for t in x['trace']] for x in r]); at = [t['step'] for t in r[0]['trace']]
            did = np.array([np.sum(list(x['did'].values()), axis=0) for x in r], float); free = 100 * (did[:, 2] / did[:, 0]).mean(); ax.plot(at, far_.mean(0), color=c, lw=2.4); ax.fill_between(at, *np.quantile(far_, (.1, .9), axis=0), color=c, alpha=.13, lw=0); ax.text(at[-1], far_.mean(0)[-1] + .05, f'{"no heat" if h == "0" else "heat 0.05"}: {free:.0f}% free changes', ha='right', color=c, fontsize=10.5, weight='bold')
        box(ax, NAME[g], 'placements', 'how far a segment is from where it began (blocks)' if g == 'core' else ''); ax.set_xticks([0, 20000, 38000], ['0', '20,000', '38,000'])
    save(fig, '1_cage', 'A cage with a flat floor: many changes are free, but nobody gets far', 'Finished flyers go on for 40,000 placements. Free = the change is taken and the weight stays the same. Line: mean over the flyers, band: 8 of 10 flyers.')
def two():
    got = {tuple(r['key'][:4]): r for r in rows('plant') if 'begin' in r}; fig, axes = plt.subplots(1, 3, figsize=(14, 5), dpi=120, sharey=True)
    for ax, g in zip(axes, THREE):
        ids = [s for s in range(1, 25) if all((g, s, h, k) in got for h in ('0', '0.1', '0.2') for k in ('none', 'joints', 'fault'))]
        for k, c, l in (('fault', ORANGE, 'half of the flyer 2 blocks away'), ('joints', PURPLE, 'only the joints made anew'), ('none', GREY, 'nothing done')):
            w = lambda h, which: [weight(got[g, s, h, k][which]) - weight(got[g, s, h, k]['begin']) for s in ids]; bars(ax, np.arange(3) + dict(fault=-.08, joints=0, none=.08)[k], [w('0', 'cold'), w('0', 'end'), w('0.1', 'end')], c, l, lw=0)
        ax.axhline(0, color=SOFT, lw=1); box(ax, f'{NAME[g]} ({len(ids)} flyers)', '', 'change of weight (down is lighter)' if g == 'core' else ''); ax.set_xticks([0, 1, 2], ['after 1,500\ncold ones', 'and 16,000 more\ncold ones', 'or 16,000 more\nfrom heat 0.1'])
    legend(axes[0]); save(fig, '2_fault', 'A fault made by hand: dear while it is cold, nearly paid for with a little heat', 'One half of a finished flyer is moved 2 blocks by force and repaired. Only flyers in which all three cases fit. Bars: standard error.')
def three():
    fig, axes = plt.subplots(1, 3, figsize=(14, 5), dpi=120, sharey=True)
    for ax, g in zip(axes, THREE):
        for k, c, l in (('chance', ORANGE, 'a group picked by chance'), ('springs', BLUE, 'a group from the eigenvectors'), ('one', GREY, 'one segment')):
            r = [x for x in rows('stiff') if x['key'][:2] == [g, k] and x['relaxed']]; v = [[weight(x['relaxed']) - weight(x['begin']) for x in r if abs(x['by']) == b] for b in range(4)]; ax.plot(range(4), [np.median(q) for q in v], color=c, lw=2.4, marker='o', ms=7, label=l); ax.fill_between(range(4), [np.quantile(q, .25) for q in v], [np.quantile(q, .75) for q in v], color=c, alpha=.1, lw=0)
        box(ax, NAME[g], 'moved by force (blocks)', 'change of weight, after 300 cold placements' if g == 'core' else ''); ax.set_xticks(range(4)); ax.set_ylim(0)
    legend(axes[2]); save(fig, '3_stiff', 'Moving a group costs weight at every distance, and the eigenvectors do not find easier groups', '0 blocks = only the joints at the edge out and in again. Line: middle of all tries, band: the middle half. A single segment springs back, so the distance does not matter for it.')
def four():
    import heats; fig, axes = plt.subplots(1, 3, figsize=(14, 5), dpi=120, sharey=True); H = ['0.02', '0.05', '0.1', '0.15', '0.2', '0.3', '0.4', '0.6']
    for ax, g in zip(axes, THREE):
        t = [heats.table(g, h, 20000) for h in H]; x = range(len(H)); gain = [q['gain'] for q in t]; ax.plot(x, [min(q['hot'] - q['begin'], 1.2) if q['hot'] - q['begin'] < 1.2 else np.nan for q in t], color=ORANGE, lw=2, ls='--', label='while hot'); ax.errorbar(x, [q[0] for q in gain], [q[1] for q in gain], color=BLUE, lw=2.4, marker='o', ms=7, label='cooled at once'); b = int(np.argmin([q[0] for q in gain])); ax.annotate(f'best: heat {H[b]}', (b, gain[b][0]), (b + .3, gain[b][0] - .2), color=INK, fontsize=10.5)
        ax.axhline(0, color=SOFT, lw=1); ax.set_ylim(-.6, 1.2); ax.set_xticks(x, H); box(ax, NAME[g], 'heat, the same for 20,000 placements', 'change of weight (down is lighter)' if g == 'core' else '')
    legend(axes[0]); save(fig, '4_heat', 'Every graph has its own best heat: just before the hot flyer gets heavier', 'Finished flyers at a steady heat, then 4,000 placements without. Bars: standard error over the flyers.')
def five():
    import sched_table; from sched import NAMES; fig, axes = plt.subplots(1, 3, figsize=(15, 5.4), dpi=120, gridspec_kw=dict(width_ratios=[1, 1, 1])); y = np.arange(len(NAMES))[::-1]; say = lambda n: n.replace('straight', 'from').replace('rule', 'by itself, +').replace('log', 'halving from 0.5') + (' to 0' if n.startswith('straight') else '')
    for ax, b in zip(axes, (16000, 64000)):
        a, n = sched_table.against(b); v = [err(a[k][0]) for k in NAMES]
        for q, (m, s), k in zip(y, v, NAMES): ax.errorbar(m, q, xerr=s, color=ORANGE if m - 2 * s > 0 else BLUE, marker='o', ms=7, elinewidth=1.6)
        ax.axvline(0, color=SOFT, lw=1); box(ax, f'{b:,} placements, {n} flyers of 7 graphs', 'level against the mean (left is lighter)'); ax.set_yticks(y, [say(k) for k in NAMES] if b == 16000 else [''] * len(y)); ax.set_xlim(-.3, .3)
    f = sched_table.four()
    for q, k in zip(y, NAMES): m, s = err(f[k][:, 0]); axes[2].errorbar(m, q, xerr=s, color=PURPLE, marker='o', ms=7, elinewidth=1.6)
    axes[2].axvline(0, color=SOFT, lw=1); axes[2].set_yticks(y, [''] * len(y)); box(axes[2], 'one long cooling against the best of four short', 'level (right: the four short ones are lighter)'); save(fig, '5_cooling', 'The way of cooling hardly matters, only the ends lose; four short ones are at least as good as a long one', 'Scrambled flyers, equal numbers of placements. "By itself": the heat follows the flyer so that it stays that much heavier than its lightest. Orange: worse by more than 2 errors.', left=.12, wspace=.08)
def kinds(g):
    r = [x for x in rows('basin') if x['key'][0] == g and 'end' in x]; f = np.array([far(x['shape']) for x in r]); D = np.sqrt(((f[:, None] - f[None]) ** 2).mean(-1)); i, j = np.unravel_index(D.argmax(), D.shape); a = D[:, i] < D[:, j]; L = np.array([size(x['shape'])[0] for x in r]); return r, D, a if L[a].mean() > L[~a].mean() else ~a
def six():
    r, D, long = kinds('core'); fig, axes = plt.subplots(1, 4, figsize=(16, 5.2), dpi=120, gridspec_kw=dict(width_ratios=[1.1, 1.1, 1, 1.1])); a, _ = arrows('core')
    for ax, which, c, t in ((axes[0], long, BLUE, 'long'), (axes[1], ~long, ORANGE, 'wide')):
        x = [q for q, w in zip(r, which) if w]; k = np.where(which)[0]; m = np.array(x[int(np.argmin(D[np.ix_(k, k)].sum(1)))]['shape']['middle']); m = m - m.mean(0); u, s, v = np.linalg.svd(m[:, :2]); side = m[:, :2] @ v[0]
        for p, q, _ in a: ax.plot([m[p, 2], m[q, 2]], [side[p], side[q]], color=GRID if {p, q} - {2, 3, 4, 5, 6} else c, lw=2 if {p, q} - {2, 3, 4, 5, 6} else 3.5, zorder=1)
        ax.scatter(m[:, 2], side, s=230, color='white', edgecolor=c, lw=2, zorder=2); [ax.text(m[i, 2], side[i], i, ha='center', va='center', fontsize=10, color=INK, zorder=3) for i in range(len(m))]; ax.set_xlim(-8, 10); ax.set_ylim(-6, 6)
        w = [weight(q['end']) for q in x]; box(ax, f'{t}: {len(x)} flyers, weight {np.mean(w):.2f}', 'along the flight (blocks)', 'across (blocks)' if t == 'long' else '')
    same = np.array([x['key'][1] for x in r]); iu = np.triu_indices(len(r), 1); s = (same[:, None] == same[None])[iu]; b = np.arange(0, 4.01, .2); axes[2].hist([D[iu][~s], D[iu][s]], b, stacked=True, color=[GREY, PURPLE], label=['from two starts', 'from the same start']); box(axes[2], 'how different are two flyers?', 'blocks', 'pairs'); legend(axes[2])
    for g, c, l in (('core', BLUE, 'core'), ('machine', ORANGE, 'N4, 15 segments'), ('n4', PURPLE, 'N4, 20 segments'), ('n3', GREY, 'N3, 13 segments')):
        q = [x for x in rows('basin') if x['key'][0] == g and 'end' in x]; ids = sorted({x['key'][1] for x in q}); axes[3].scatter(*[[np.mean([size(x[w])[0] for x in q if x['key'][1] == i]) for i in ids] for w in ('first', 'shape')], color=c, s=34, label=l, alpha=.8, lw=0)
    axes[3].plot([5, 37], [5, 37], color=SOFT, lw=1); box(axes[3], 'length of the flyer (blocks)', 'before scrambling and cooling', 'after'); legend(axes[3]); save(fig, '6_outline', 'What heat hardly changes: the outline. The core has two kinds, and only 7 of 144 tries went over to the other', 'Left: the most typical flyer of each kind, dots are the middles of segments. 12 flyers per graph, scrambled at heat 0.6 (1,500, 10,000 or 40,000 placements) and cooled, 4 times each; all tries are in.', left=.04, wspace=.2)
def chain_loads(file): l, sh = crystal.shape(file); return [x - 20 for x in l[5:]], crystal.joints(sh, len(l))[0]
def seven():
    files = [f'{OUT}/n3_known_0.flyer'] + zone.START; fig, ax = plt.subplots(figsize=(14, 5.8), dpi=120); colour = {8: '#cfe3fa', 9: '#f9c39f', 10: ORANGE}
    for k, f in enumerate(files):
        l, st = chain_loads(f); y = len(files) - k + (.5 if k == 0 else 0)
        for i, v in enumerate(l):
            ax.add_patch(plt.Rectangle((i + .06, y - .36), .88, .72, color=colour.get(max(8, min(v, 10))), lw=0)); ax.text(i + .5, y, v, ha='center', va='center', fontsize=9.5, color=INK)
            if i and st[i - 1][:2] != (0, 0): ax.plot([i, i], [y - .43, y + .43], color=PURPLE, lw=3)
        ax.text(-.3, y, 'known best' if k == 0 else f'builder {k}', ha='right', va='center', fontsize=10.5, color=SOFT)
    ax.set_xlim(-2.6, 24.2); ax.set_ylim(.3, len(files) + 1.1); ax.axis('off'); ax.text(0, .32, 'back', color=SOFT); ax.text(24, .32, 'front', color=SOFT, ha='right'); save(fig, '7_chain', 'Long chains are good stretches with kinks between them', 'N3, 24 segments that push each other: how many blocks each one moves. Purple: the next segment lies sideways of this one instead of straight ahead. Light blue: 8 or less, the best possible in a long chain.', left=.02, bottom=.03, top=.86)
def eight():
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), dpi=120, gridspec_kw=dict(width_ratios=[1, 1.15, 1.15])); q = {}
    for f in zone.START:
        l, st = chain_loads(f)
        for i in range(3, 23): q.setdefault((st[i - 1][:2] != (0, 0)) + (i < len(st) and st[i][:2] != (0, 0)), []).append(l[i])
    for x in range(3):
        v = q[x]; low = 0
        for t, c in (((0, 8), '#cfe3fa'), ((9, 9), '#f9c39f'), ((10, 99), ORANGE)): p = 100 * np.mean([t[0] <= a <= t[1] for a in v]); axes[0].bar(x, p, bottom=low, color=c, width=.62, label={0: '8 or less', 9: '9', 10: '10'}[t[0]] if x == 0 else None); axes[0].text(x, low + p / 2, f'{p:.0f}%', ha='center', va='center', color=INK, fontsize=10.5) if p > 4 else 0; low += p
    axes[0].set_xticks(range(3), [f'{t}\n({len(q[k])} segments)' for k, t in enumerate(('straight', 'kink on one side', 'kink on both'))]); box(axes[0], 'N3: blocks that a segment moves', '', 'percent of the segments'); legend(axes[0], loc='upper left', ncol=3); axes[0].set_ylim(0, 116)
    for ax, name, best, b in ((axes[1], 'tilt', 8, 5), (axes[2], 'tilt4', 10, 6)):
        r = rows(name); count = lambda loads: sum(max(0, l - 20 - best) for l in loads[b:][3:-1]); times = sorted({x['key'][5] for x in r})
        begin = [count(crystal_loads(f'{OUT}/chains/n{3 if best == 8 else 4}_{s}.flyer', best)) for s in range(1, 9)]
        for (w, shift), c, l, dash in ((('back', False), GREY, 'back end cheap', '--'), (('flat', False), GREY, 'usual', '-'), (('front', False), BLUE, 'front end cheap', '-'), (('flat', True), PURPLE, 'shifts', '-'), (('front', True), ORANGE, 'shifts and front end cheap', '-')):
            v = [(t, per_start([(x['key'][3], count(x['end'])) for x in r if x['key'][0] == w and x['key'][2] == '0.03' and x['key'][6] == shift and x['key'][5] == t])) for t in times if any(x['key'][0] == w and x['key'][2] == '0.03' and x['key'][6] == shift and x['key'][5] == t for x in r)]
            if v: xs = [0] + [1 + times.index(t) for t, _ in v]; ax.errorbar(xs, [np.mean(begin)] + [m for _, (m, _) in v], [0] + [e for _, (_, e) in v], color=c, ls=dash, lw=2.4, marker='o', ms=7, elinewidth=1.4, label=l)
        ax.set_xticks(range(len(times) + 1), ['0'] + [f'{t:,}' for t in times]); ax.set_ylim(0); box(ax, f'N{3 if best == 8 else 4}: faults left (blocks above {best} in 20 segments)', 'more placements, at little heat'); legend(ax, loc='lower left')
    save(fig, '8_pass_on', 'The kinks are what is heavy. Shifting everything in front, and passing faults on to the front, takes them out', 'Left: 8 chains of the builder. Middle and right: those chains and 8 at N4 go on. Bars: standard error over the chains.', left=.045)
def crystal_loads(file, best):
    r = subprocess.run([lab.EXE.replace('gc-lab4.exe', 'gc-lab9.exe'), 'lab', f'{OUT}/n{3 if best == 8 else 4}_24.t', file, '--phases', '1:0:0'], capture_output=True, text=True).stdout; return json.loads(r)['begin']
def nine():
    r = [x for x in rows('needed') if 'begin' in x and not x['control'] and x['key'][4] == 12000]; r.sort(key=lambda x: (THREE.index(x['key'][0]), len(x['needed']))); fig, axes = plt.subplots(1, 2, figsize=(14, 5.4), dpi=120, gridspec_kw=dict(width_ratios=[1.5, 1])); c = dict(core=BLUE, n3=ORANGE, n4=PURPLE)
    for i, x in enumerate(r): axes[0].bar(i, 100 * len(x['other']) / x['pistons'], color='#e3e3e3', width=.8); axes[0].bar(i, 100 * len(x['needed']) / x['pistons'], color=c[x['key'][0]], width=.8); axes[0].text(i, 100 * len(x['needed']) / x['pistons'] + 1.5, len(x['needed']), ha='center', fontsize=10, color=INK)
    axes[0].set_xticks([np.mean([i for i, x in enumerate(r) if x['key'][0] == g]) for g in THREE], [NAME[g] for g in THREE]); box(axes[0], 'pistons that lie otherwise: grey when the PL fell, colour what was needed', '', 'percent of all pistons')
    for g in THREE: q = [x for x in r if x['key'][0] == g]; axes[1].scatter([THREE.index(g) + .05 * (i - len(q) / 2) for i in range(len(q))], [weight(x['loads']) - weight(x['begin']) for x in q], color=c[g], s=60, alpha=.85, lw=0)
    axes[1].axhline(0, color=SOFT, lw=1); axes[1].set_xticks(range(3), [NAME[g] for g in THREE]); axes[1].set_xlim(-.6, 2.6); box(axes[1], 'what the needed changes do to the weight', '', 'change of weight (up is heavier)'); save(fig, '9_needed', 'One PL less needs few pistons, but the flyer as a whole mostly gets no lighter by that', f'Heated until the PL was one lower, then all went back that could with the PL still lower. Every column is one try ({len(r)} of 19 in which the PL fell; in the others the way back is unsure).')
def ten():
    import walls; fig, axes = plt.subplots(1, 2, figsize=(17, 5.4), dpi=120); colour = ['#a9cdf6', '#b9e3b4', '#d6c2f7', '#f8e08e']; sign = ['↑', '↓', '→', '←']
    last = {(r['key'][0], r['key'][3]): r for r in rows('tilt') if r['key'][5] == 920000}
    for ax, t in ((axes[0], 'as the builder made them'), (axes[1], 'after 920,000 placements with shifts, front end cheap')):
        for k in range(8):
            if ax is axes[0]: l, sh = crystal.shape(zone.START[k])
            else: l, sh = last['front', k]['end'], last['front', k]['shapes'][2]
            for i in range(24):
                v, w = l[i + 5] - 20, walls.way(sh, i + 5); d = walls.T.index(w) if w in walls.T and v <= 8 else None; ax.add_patch(plt.Rectangle((i + .04, 8 - k - .37), .92, .74, color=ORANGE if v > 8 else '#e6e6e6' if d is None else colour[d], lw=0)); ax.text(i + .5, 8 - k, v, ha='center', va='center', fontsize=9, color=INK)
        ax.set_xlim(-.2, 24.2); ax.set_ylim(.1, 8.6); ax.axis('off'); ax.set_title(t, loc='left', fontsize=12, color=INK); ax.text(0, .22, 'back', color=SOFT); ax.text(24, .22, 'front', color=SOFT, ha='right')
    [axes[1].text(6.2 + 2.6 * i, .22, f'■', color=c, fontsize=15, va='center') for i, c in enumerate(colour)]; axes[1].text(16.8, .22, 'the 4 directions', color=SOFT)
    save(fig, '10_walls', 'What a kink is: a wall between two stretches of the same best pattern that point in different directions', 'N3. Blue, green, purple, yellow: the best pattern, turned in one of its 4 directions. Orange: heavier than the best. Grey: 8 or less, but another pattern. A wall can only go away at an end.', left=.012, wspace=.03, bottom=.02, top=.8)
ALL = [one, two, three, four, five, six, seven, eight, nine, ten]
if __name__ == '__main__':
    os.makedirs(f'{HERE}/report', exist_ok=True); [f() for i, f in enumerate(ALL, 1) if not sys.argv[1:] or str(i) in sys.argv[1:]]
