"""Pictures of tiles: picture.py OUT.png "TITLE=FILE.jsonl:PULLS" ..   For each the lightest tile of that file with so many pulls, right before it starts to move (tick 0): one segment, the pistons that move it, and pale the copies of the segment that carry those.
The flyer goes to the right. An arrow on a piston says where it moves the segment to: away from the piston (push) or towards it (pull)."""
import json, math, sys; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.colors import to_rgb
GLUE, POWER, PUSH, PULL, INK, SOFT, BACK = '#7cc576', '#c8102e', '#b9854a', '#4a6fb5', '#1f1f1e', '#6b6a66', '#fcfcfb'
PALE = ['#e9c46a', '#b8a1e0', '#8fd0d6', '#f0a58f', '#b7c4cf']
flat = lambda x, y, z: (x * .92 + y * .46, z * 1. + y * .34 - x * .16)  # looked at from the right, a bit from above; y goes away from us
shade = lambda colour, f: tuple(min(1, max(0, c * f if f <= 1 else c + (1 - c) * (f - 1))) for c in to_rgb(colour))
def cube(ax, x, y, z, colour, order):
    for corners, f in ((((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), 1.35), (((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), 1.), (((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), .78)):
        ax.fill(*zip(*(flat(x + a, y + b, z + c) for a, b, c in corners)), facecolor=shade(colour, f), edgecolor=shade(colour, .5), linewidth=.9, zorder=order, joinstyle='round')
def arrow(ax, x, y, z, way, order):
    for top in (False, True):
        a, b = (.2, .8) if way > 0 else (.8, .2); at = (lambda u: flat(x + u, y + .5, z + 1)) if top else (lambda u: flat(x + u, y, z + .5))
        ax.annotate('', at(b), at(a), arrowprops=dict(arrowstyle='-|>', color='white', lw=2, mutation_scale=13, shrinkA=0, shrinkB=0), zorder=order)
def scene(ax, blocks):
    for n, ((x, y, z), (colour, way)) in enumerate(sorted(blocks.items(), key=lambda b: (-b[0][1], b[0][2], b[0][0]))):
        cube(ax, x, y, z, colour, 2 * n + 2)
        if way: arrow(ax, x, y, z, way, 2 * n + 3)
    ax.set_aspect('equal'); ax.axis('off'); ax.margins(.03)
def draw(bare, full, words, title, d):
    m, c = d['moves'], d['cycle']; word = d.get('word') or '10' * m + '0' * (c - 2 * m); made = lambda t: t // c * m + word[:t % c].count('1'); blocks, by = {}, {}
    for kind, y, z, x in d['cells']: blocks[x, y, z] = GLUE if kind == 'Glue' else POWER, 0
    for p in d['pistons']: y, z, x = p['at']; blocks[x, y, z] = (PULL, -1) if p['pull'] else (PUSH, 1); b = p['by']; by.setdefault((*b['to'], b['x'], b['lag']), []).append(p)
    scene(bare, blocks); blocks = dict(blocks)
    for (y, z, x, lag), colour in zip(by, PALE):
        for _, v, w, u in d['cells']: blocks.setdefault((u + x + made(-lag), v + y, w + z), (colour, 0))
    scene(full, blocks); words.axis('off'); words.set_xlim(0, 1); words.set_ylim(0, 1); glue = sum(k == 'Glue' for k, *_ in d['cells']); line = lambda i: .8 - .11 * i
    words.text(0, .95, title, color=SOFT, fontsize=13, va='center'); words.text(0, line(.35), f"PL{d['pl']}", color=INK, fontsize=26, fontweight='bold', va='center')
    words.text(0, line(1.8), f"{glue} glue, {len(d['cells']) - glue} redstone, {len(d['pistons'])} pistons", color=INK, fontsize=12, va='center'); words.text(0, line(2.9), 'Who carries the pistons:', color=SOFT, fontsize=11, va='center')
    for i, ((_, _, _, lag), ps) in enumerate(by.items()):
        n = [sum(p['pull'] == k for p in ps) for k in (False, True)]; what = ', '.join(f'{k} {name}' for k, name in zip(n, ('push' if n[0] == 1 else 'pushes', 'pull' if n[1] == 1 else 'pulls')) if k)
        words.scatter([.025], [line(3.8 + .85 * i)], marker='s', s=110, color=PALE[i], edgecolor=shade(PALE[i], .5)); words.text(.08, line(3.8 + .85 * i), f'{what}: starts {lag} ticks later', color=INK, fontsize=12, va='center')
if __name__ == '__main__':
    out, *what = sys.argv[1:]; n = len(what); fig, axes = plt.subplots(n, 3, figsize=(14, 4.3 * n + 1), facecolor=BACK, squeeze=False, width_ratios=(1, 1.1, 1.45))
    for row, w in zip(axes, what):
        title, rest = w.split('='); file, pulls = rest.rsplit(':', 1); draw(row[1], row[2], row[0], title, min((json.loads(l) for l in open(file) if f'"pulls":{pulls}' in l), key=lambda d: d['pl']))
    fig.subplots_adjust(.04, .02, .98, 1 - 1.1 / (4.3 * n + 1), .08, .14); top = 1 - .3 / (4.3 * n + 1)
    for i, (colour, name) in enumerate(((GLUE, 'glue'), (POWER, 'redstone'), (PUSH, 'piston that pushes'), (PULL, 'sticky piston that pulls'))): fig.text(.04 + (0, .08, .19, .36)[i], top, '\u25a0', color=colour, fontsize=18, va='center'); fig.text(.06 + (0, .08, .19, .36)[i], top, name, color=INK, fontsize=12, va='center')
    for ax, name in zip(axes[0][1:], ('One segment and its pistons', 'With the copies that carry them')): box = ax.get_position(); fig.text(box.x0, 1 - .85 / (4.3 * n + 1), name, color=SOFT, fontsize=13, va='center')
    fig.savefig(out, dpi=85, facecolor=BACK)
