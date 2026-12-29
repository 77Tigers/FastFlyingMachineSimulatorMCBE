"""The charts of REPORT.md, from the logs in out/: charts.py"""
import collections, json, os, statistics as st, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import compare, graphs, next_step
INK, SOFT, GRID, BLUE, ORANGE, AQUA = '#191919', '#666666', '#e7e7e7', '#257de0', '#f47230', '#00b894'
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Segoe UI', 'Arial'], 'font.size': 11, 'axes.edgecolor': '#c2c2c2', 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT, 'text.color': INK, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlelocation': 'left', 'axes.titlesize': 11, 'legend.frameon': False})
HERE = compare.HERE; exe = f'{HERE}/out/dear.exe'; level = next_step.level
rows = [json.loads(l) for l in open(f'{HERE}/out/compare.jsonl')]; rows = [r for r in rows if r['loads']]
bank = {n: level(graphs.look(exe, compare.bank(n))[1]) for n in compare.BANK['tune'].split() + compare.BANK['held'].split()}
NAMES = {'pl10_nineteen_segments_3bps': '19 segments, 3 bps', 'pl14_twenty_one_segments_333': '21 segments, 3.33 bps', 'pl19_loop_of_6_and_chains_357': 'loop of 6, 3.57 bps', 'pl27_loop_of_9_and_chain_389': 'loop of 9, 3.89 bps', 'pl30_loop_of_5_and_chain_400': 'loop of 5, 4 bps', 'pl6_branched23_2p5': '23 segments, 2.5 bps', 'pl18_ring13_40_13': 'ring of 13, 3.08 bps'}
def save(fig, name): fig.savefig(f'{HERE}/{name}.png', dpi=110, bbox_inches='tight', facecolor='white'); plt.close(fig); print(name)
def hints():
    """What each hint is worth: how far above the good flyer the middle build ends."""
    ways = [('nothing', 'SPOT=1000', 'few.exe'), ('who makes which moves', 'SPOT=1000,HINT=1,HINT_KIND=choice', 'few.exe'), ('+ kind of piston', 'SPOT=1000,HINT=1,HINT_KIND=spot', 'few.exe'), ('+ its exact place', 'SPOT=1000,HINT=1,HINT_KIND=place', 'few.exe'), ('all but connecting glue', 'bones', None)]
    fig, ax = plt.subplots(figsize=(8, 3.6)); base = {n: bank[n] for n in NAMES}
    extra = json.load(open(f'{HERE}/out/bones.json'))
    for k, (title, way, e) in enumerate(ways):
        d = []
        for n in NAMES:
            v = [level(r['loads']) for r in rows if (r['graph'], r['way'], r['exe'], r['factor']) == (n, way, e, .5)] if e else [extra[n]]
            d.append(st.median(v) - base[n])
        y = len(ways) - 1 - k; ax.scatter(d, [y] * len(d), s=70, color=BLUE, edgecolor='white', linewidth=1.5, zorder=3, alpha=.9); ax.plot([st.mean(d)] * 2, [y - .28, y + .28], color=ORANGE, lw=3, zorder=4)
        ax.text(4.15, y, f'{st.mean(d):+.1f}', va='center', color=INK)
    ax.set_yticks(range(len(ways)), [w[0] for w in ways][::-1], color=INK); ax.axvline(0, color='#c2c2c2', lw=1); ax.grid(axis='x', color=GRID); ax.set_axisbelow(True); ax.set_xlim(-.2, 4.5); ax.set_xlabel('PL above the good flyer (a dot is a graph, the bar their mean)'); ax.tick_params(length=0); ax.set_title('The builder gets a hint about a good flyer'); save(fig, '1_hints')
def steps():
    """The level against the steps, new builds from nothing."""
    good = [n for n in NAMES if n != 'pl18_ring13_40_13']; got = collections.defaultdict(list)
    for r in rows:
        if r['graph'] in good and r['way'] in ('SPOT=1000', 'SPOT=1000,HEAT=0.05') and r['exe'] in ('heat.exe', 'few.exe', 'lag.exe', 'dear.exe'): got[r['graph'], r['factor']].append(level(r['loads']))
    for r in map(json.loads, open(f'{HERE}/out/long.jsonl')):
        if r['name'] in good and r['how'] == 'long 128' and r['level']: got[r['name'], 128].append(r['level'])
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.2), sharex=True); f = [.5, 2, 8, 32, 128]
    for ax, n in zip(axes.flat, good):
        for x in f: ax.scatter([x] * len(got[n, x]), got[n, x], s=16, color=BLUE, alpha=.35, linewidth=0)
        ax.plot([x for x in f if got[n, x]], [st.median(got[n, x]) for x in f if got[n, x]], color=BLUE, lw=2, marker='o', ms=6); ax.axhline(bank[n], color=ORANGE, lw=2); ax.set_xscale('log', base=2); ax.set_xticks(f, ['½', '2', '8', '32', '128']); ax.set_title(NAMES[n]); ax.grid(axis='y', color=GRID); ax.set_axisbelow(True)
    axes[0, 0].text(.5, bank[good[0]] + .06, 'flyer of the bank', color=INK, fontsize=9.5)
    axes[1, 1].set_xlabel('steps of the build (1: the usual, about 3 s with 8 threads)'); axes[0, 0].set_ylabel('PL with a fraction'); axes[1, 0].set_ylabel('PL with a fraction'); fig.tight_layout(); save(fig, '2_steps')
    return got
def holes():
    """Per segment of a flyer: how often it is as light again after that segment was taken out."""
    got = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in map(json.loads, open(f'{HERE}/out/holes.jsonl')):
        if not r['more']: got[r['graph']][r['seg']].append(r['level'] <= r['good'] + 1e-6)
    fig, ax = plt.subplots(figsize=(8, .42 * len(got) + 1.2))
    for y, (n, by) in enumerate(sorted(got.items(), key=lambda g: st.mean(map(st.mean, g[1].values())))):
        v = sorted(st.mean(x) for x in by.values()); a, c = sum(x == 0 for x in v) / len(v), sum(x == 1 for x in v) / len(v)
        for left, width, color in ((0, a, ORANGE), (a, 1 - a - c, '#d9d9d9'), (1 - c, c, BLUE)): ax.barh(y, max(0, width - .004), left=left, color=color, height=.7)
        ax.text(-.01, y, NAMES.get(n, '19 other segments, 3 bps' if n == 'pl11_nineteen_segments_3bps' else n), ha='right', va='center')
    ax.set_yticks([]); ax.set_xlim(0, 1); ax.set_xticks([0, .5, 1], ['0', '50%', 'all segments']); ax.spines['left'].set_visible(False)
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (ORANGE, '#d9d9d9', BLUE)], ['never as light again', 'sometimes', 'always'], loc='lower center', bbox_to_anchor=(.4, 1), ncol=3); save(fig, '3_holes')
def walls():
    """Break k segments: as light again, against the steps."""
    six = [n for n in NAMES if n != 'pl18_ring13_40_13']; fig, ax = plt.subplots(figsize=(6.4, 3.6)); f = [.5, 2, 4]
    for title, way, color in (('1 segment out', 'FROM=1,BREAK=1', BLUE), ('2 out', 'FROM=1,BREAK=2', ORANGE), ('4 out', 'FROM=1,BREAK=4', AQUA), ('from nothing', 'now', '#8a8a8a')):
        v = [st.mean(level(r['loads']) <= bank[r['graph']] + 1e-6 for r in rows if r['way'] == way and r['factor'] == x and r['graph'] in six and r['exe'] in ('keep.exe', 'cycle.exe') and r['seed'] <= 6) for x in f]
        ax.plot(f, v, color=color, lw=2, marker='o', ms=7); ax.text(4.25, v[-1], title, va='center')
    ax.set_xscale('log', base=2); ax.set_xticks(f, ['½', '2', '4']); ax.set_ylim(0, 1); ax.set_yticks([0, .5, 1], ['0', '50%', '100%']); ax.grid(axis='y', color=GRID); ax.set_axisbelow(True); ax.set_xlabel('steps (1: the usual)'); ax.set_title('Builds that are as light as the good flyer again'); save(fig, '4_walls')
def spare():
    """What decides whether a hole can be filled (out/slack.json of slack.py, and the outcome of tight.py)."""
    rows = json.load(open(f'{HERE}/out/slack.json')); fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True, gridspec_kw=dict(width_ratios=[5, 4, 2.4]))
    for ax, k, top, title in ((axes[0], 3, 4, 'Spare blocks of the segment'), (axes[1], 5, 4, 'Segments that it pushes, pulls or is moved by')):
        g = collections.defaultdict(list); [g[min(r[k], top)].append(r[2]) for r in rows]
        for x in sorted(g): ax.bar(x, st.mean(g[x]), width=.7, color=BLUE); ax.text(x, st.mean(g[x]) + .02, f'{st.mean(g[x]):.0%}', ha='center'); ax.text(x, -.17, f'{len(g[x])} holes', ha='center', color=SOFT, fontsize=9)
        ax.set_xticks(sorted(g), [f'{x}+' if x == 4 and k == 3 else str(x) for x in sorted(g)]); ax.set_title(title)
    for x, v, color in ((0, 122 / 156, BLUE), (1, 72 / 156, ORANGE)): axes[2].bar(x, v, width=.7, color=color); axes[2].text(x, v + .02, f'{v:.0%}', ha='center')
    axes[2].set_xticks([0, 1], ['as they are', 'spare blocks\ntaken away']); axes[2].set_title('The easy holes only'); axes[0].set_ylabel('filled again'); axes[0].set_ylim(0, 1.1); axes[0].set_yticks([0, .5, 1], ['0', '50%', '100%'])
    for ax in axes: ax.grid(axis='y', color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0)
    fig.tight_layout(); save(fig, '6_spare')
GIVEN = {'pl10_nineteen_segments_3bps': ('1,3,5,6,10,0,2,12,8', '~1,3,5,6,10,0,2,12'), 'pl14_twenty_one_segments_333': ('0,4,5,6,7,9,3,2,11', '~0,4,5,6,7,9,3,2,11'), 'pl19_loop_of_6_and_chains_357': ('0,1,2,3,4,5,6,7,8,9', '~0,1,2,3,4,5,6,7,8,9'), 'pl27_loop_of_9_and_chain_389': ('0,1,2,3,4,5,6,7,12', '~0,1,2,3,4,5,6,7,12'), 'pl30_loop_of_5_and_chain_400': ('0,1,2,3,4,5,6,11', '~0,1,3,4,5,6,11')}
def given():
    """The hard part of the good flyer given, or the rest, or nothing: how far above it every build ends (core.py, 8 times the steps)."""
    said = ''.join(open(f'{HERE}/out/core{k}.txt').read() for k in (1, 2, 3, 4)).splitlines(); fig, ax = plt.subplots(figsize=(9, 4)); rng = __import__('random').Random(1)
    def found(n, what): return json.loads(next(l for l in said if l.startswith(f'{n} given {what}:')).split(' [')[1].split(']')[0].join('[]'))
    for y, (n, (hard, rest)) in enumerate(list(GIVEN.items())[::-1]):
        for k, (v, color) in enumerate(((found(n, hard), BLUE), (found(n, rest), ORANGE), ([level(r['loads']) for r in rows if r['graph'] == n and r['factor'] == 8 and r['way'] in ('SPOT=1000', 'SPOT=1000,HEAT=0.05') and r['exe'] in ('heat.exe', 'dear.exe')], '#8a8a8a'))):
            ax.scatter([x - bank[n] for x in v], [y + .27 - .27 * k + rng.uniform(-.06, .06) for _ in v], s=34, color=color, alpha=.6, linewidth=0, zorder=3)
        ax.text(-1, y, NAMES[n] + f'\n{len(hard.split(","))} given', ha='right', va='center', linespacing=1.4)
        if y: ax.axhline(y - .5, color=GRID, lw=1)
    ax.axvline(0, color='#c2c2c2', lw=1); ax.set_xlim(-.9, 4.9); ax.set_yticks([]); ax.spines['left'].set_visible(False); ax.grid(axis='x', color=GRID); ax.set_axisbelow(True); ax.set_xlabel('PL above the good flyer (a dot is a build)')
    ax.legend([plt.Line2D([], [], marker='o', ls='', ms=7, color=c) for c in (BLUE, ORANGE, '#8a8a8a')], ['the hard part given', 'the rest given', 'nothing given'], loc='lower center', bbox_to_anchor=(.4, 1), ncol=3); save(fig, '5_given')
if __name__ == '__main__':
    for name in sys.argv[1:] or ['hints', 'steps', 'holes', 'walls', 'spare', 'given']: globals()[name]()
