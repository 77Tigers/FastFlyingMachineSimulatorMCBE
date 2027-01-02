"""The charts of REPORT.md, from what was measured. usage: python charts.py [records rhythms predicted parts]"""
import collections, json, os, re, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../../..'))
BLUE, ORANGE, GREEN, INK, SOFT = '#257de0', '#f47230', '#00b894', '#1f2a30', '#66757d'
plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 11, 'text.color': INK, 'axes.labelcolor': INK, 'xtick.color': SOFT, 'ytick.color': SOFT, 'axes.edgecolor': '#c9d2d6', 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#e8edef', 'axes.axisbelow': True, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left'})
def rows(name): return [json.loads(l) for l in open(os.path.join(HERE, 'out', name))]
def save(fig, name): fig.tight_layout(); fig.savefig(os.path.join(HERE, name + '.png'), dpi=110); plt.close(fig); print(name)
def records():
    """Every record of the bank by speed, and 4n - 2."""
    best = {}
    for k, v in json.load(open(os.path.join(ROOT, 'flyers/bank/catalogue.json')))['entries'].items():
        s = v['speed_bps']; n = 4 * s / (10 - 2 * s); pl = int(re.search(r'pl(\d+)', k)[1]); n = round(n) if abs(n - round(n)) < .02 * max(1, n / 3) else n
        best[round(n, 1)] = min(pl, best.get(round(n, 1), 999))
    whole = {n: p for n, p in best.items() if n == int(n) and n <= 16}; between = {n: p for n, p in best.items() if n != int(n) and n < 4}
    fig, ax = plt.subplots(figsize=(8.6, 4.6)); ax.plot([1, 16], [2, 62], color=SOFT, lw=1.5, label='4n − 2', zorder=1)
    ax.scatter(*zip(*sorted(whole.items())), s=52, color=BLUE, label='record, n moves in 2n + 4 ticks', zorder=3, edgecolor='white', linewidth=1)
    ax.scatter(*zip(*sorted(between.items())), s=52, color=ORANGE, marker='D', label='record, speeds in between', zorder=3, edgecolor='white', linewidth=1)
    for n, dx in ((3, -.1), (4, .15)): ax.annotate(f'{10 * n / (2 * n + 4):.2f} bps: PL{whole[n]}', (n, whole[n]), (n + .9, whole[n] - 6), color=INK, fontsize=10, arrowprops=dict(arrowstyle='-', color=SOFT, lw=.8))
    ax.set(xlabel='n: moves between two rests (speed = 10n / (2n + 4) bps)', ylabel='push limit', title='Whole flyers: the records lie on one line', xlim=(0.5, 16.5), ylim=(0, 65)); ax.legend(frameon=False, loc='upper left'); save(fig, 'chart_records')
    print(sorted(best.items()))
def best_words(*names):
    """Per rhythm the lowest PL of its builds."""
    best = {}
    for name in names:
        for r in rows(name):
            if r['pl'] and r['pl'] < 99: best[r['word']] = min(r['pl'], best.get(r['word'], 999))
    return best
def all_steps():
    """Per rhythm, wherever its word begins, the lowest PL over all steps between the segments."""
    best = {}
    for w, pl in best_words('grid.jsonl', 'new.jsonl', 'sweep2.jsonl', 'third.jsonl', 'shifts.jsonl').items(): w = max(w[i:] + w[:i] for i in range(len(w))); best[w] = min(pl, best.get(w, 999))
    return best
def rhythms():
    """Every rhythm above 3 bps that four pistons can do, as an endless pattern."""
    sys.path.insert(0, os.path.join(ROOT, 'tools')); import predict_pl
    names = ('regular: one run and one rest', 'mixed: runs of different lengths', 'with rests too short for a shot'); groups = [collections.defaultdict(list) for _ in names]; speeds = set()
    for w, pl in all_steps().items():
        m, c = w.count('1'), len(w); runs, still = predict_pl.look(w)
        if (m, c) not in ((4, 13), (10, 32), (7, 22), (11, 34), (4, 12)): continue
        speeds.add((m, c)); groups[2 if min(still) < 4 else 1 if len(set(runs)) > 1 else 0][m, c].append(pl)
    speeds = sorted(speeds, key=lambda k: k[0] / k[1]); fig, ax = plt.subplots(figsize=(8.6, 4.8))
    for g, (some, color, mark, label) in enumerate(zip(groups, (BLUE, ORANGE, GREEN), 'oDs', names)):
        at = [(i + (-.18, 0, .18)[g], pl) for i, k in enumerate(speeds) for pl in some[k]]; ax.scatter(*zip(*at), s=46, color=color, marker=mark, label=label, edgecolor='white', linewidth=1)
    ax.axhline(12, color=SOFT, lw=1, ls=(0, (4, 3))); ax.text(-.48, 12.5, 'PL12', color=SOFT, fontsize=10); ax.set_xticks(range(len(speeds)), [f'{m} moves in {c} rt\n{10 * m / c:.2f} bps' for m, c in speeds]); ax.grid(axis='x', visible=False)
    ax.set(ylabel='push limit of the endless pattern', title='Four pistons per segment every time, PL10 to PL31', xlim=(-.5, 4.5), ylim=(0, 36)); ax.legend(frameon=False, loc='upper right'); save(fig, 'chart_rhythms')
def predicted():
    """Measured against predict_pl.py, per speed: the ones that its two numbers were made from, and the ones that were measured after it was written."""
    sys.path.insert(0, os.path.join(ROOT, 'tools')); import predict_pl
    def points(*names):
        best = {}
        for w, pl in best_words(*names).items(): k = (w.count('1'), len(w)); best[k] = min(pl, best.get(k, 999))
        # What holds for a cycle holds for twice that cycle.
        return [(predict_pl.said(predict_pl.best(m, c)), min(pl for (a, b), pl in best.items() if m % a == 0 and m * b == c * a)) for m, c in best]
    old = points('grid.jsonl', 'new.jsonl', 'sweep2.jsonl'); new = points('third.jsonl'); near = lambda some: f'{sum(abs(a - b) <= 2 for a, b in some)} of {len(some)} within 2'
    fig, ax = plt.subplots(figsize=(6.8, 5.8)); ax.fill_between([0, 32], [-2, 30], [2, 34], color='#eef2f4', lw=0); ax.plot([0, 32], [0, 32], color=SOFT, lw=1.5)
    for some, color, mark, label in ((old, BLUE, 'o', 'the formula was made from these'), (new, ORANGE, 'D', 'predicted first, measured after')):
        ax.scatter(*zip(*some), s=48, color=color, marker=mark, edgecolor='white', linewidth=1, label=f'{label}: {near(some)}', zorder=3)
    ax.set(xlabel='predicted push limit', ylabel='measured push limit', title='Endless patterns, one dot per speed', xlim=(0, 26), ylim=(0, 26)); ax.legend(frameon=False, loc='upper left'); save(fig, 'chart_predicted')
def middles():
    """Whole flyers of one rhythm against the middle of that rhythm."""
    sys.path.insert(0, os.path.join(ROOT, 'tools')); import predict_pl
    middle = all_steps(); whole = {w[0]: pl for w, pl, _ in json.load(open(os.path.join(HERE, 'out', 'bank_words.json'))) if len(w) == 1}
    whole.update({'10100000': 6, '1010100000': 10, '101010100000': 14, '1010101000000': 14, '10101010100000': 19, '10101000000': 11})    # records that also have a segment or two with another rhythm
    both = {w: (middle[w], pl) for w, pl in whole.items() if w in middle and pl < 40}; near = {w: p for w, p in both.items() if abs(p[1] - predict_pl.whole(p[0])) <= 2.5}; far = {w: p for w, p in both.items() if w not in near}
    fig, ax = plt.subplots(figsize=(8, 5.4)); ax.plot([1, 26], [predict_pl.whole(1), predict_pl.whole(26)], color=SOFT, lw=1.5)
    for some, color, mark, label in ((near, BLUE, 'o', 'within 2.5 of 1.5 × middle − 1'), (far, ORANGE, 'D', 'heavier')): ax.scatter(*zip(*some.values()), s=52, color=color, marker=mark, edgecolor='white', linewidth=1, label=label, zorder=3)
    for w, (x, y) in both.items():
        if predict_pl.letters(w) in ('mmwmmw', 'mmmmwwv', 'mmmwmw', 'mmmmwwmmmww', 'mvmvmvmv', 'mmmww', 'mmww'): ax.annotate(predict_pl.letters(w), (x, y), (7, 4) if w == '100100100100' else (7, -13) if w in near else (-58, -4), textcoords='offset points', fontsize=9.5, color=INK)
    ax.set(xlabel='push limit of the middle', ylabel='lightest whole flyer in the bank', title='Whole flyers against their middles', xlim=(0, 26), ylim=(0, 40)); ax.legend(frameon=False, loc='upper left'); save(fig, 'chart_middles'); print({predict_pl.letters(w): p for w, p in both.items()})
if __name__ == '__main__':
    for what in sys.argv[1:] or ['records']: globals()[what]()
