"""Pictures of tiles: picture.py OUT.png "TITLE=FILE.jsonl:PULLS" ..   The lightest tile of that file with so many pulls: left one segment with the pistons that move it, right a piece of the endless flyer (no turns), a colour per segment. The flyer goes to the right."""
import itertools, json, sys; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; import numpy as np
COLOURS = ['#2a78d6', '#1baf7a', '#eda100', '#4a3aa7', '#e34948', '#e87ba4', '#008300', '#eb6834']
def cubes(ax, blocks):
    """blocks: (y, z, x), colour, alpha"""
    lo = np.array([min(b[0][k] for b in blocks) for k in (2, 0, 1)]); size = np.array([max(b[0][k] for b in blocks) for k in (2, 0, 1)]) - lo + 1
    full, face = np.zeros(size, bool), np.zeros((*size, 4))
    for (y, z, x), colour, alpha in blocks: at = tuple(np.array([x, y, z]) - lo); full[at] = True; face[at] = (*matplotlib.colors.to_rgb(colour), alpha)
    edge = face.copy(); edge[..., :3] *= .55; ax.voxels(full, facecolors=face, edgecolors=edge, linewidth=.4); ax.set_box_aspect(size); ax.set_axis_off(); ax.view_init(24, -62)
def draw(fig, row, rows, title, d):
    m, c = d['moves'], d['cycle']; made = lambda t: t // c * m + sum(d['word'][u] == '1' for u in range(t % c)); place = lambda by, p: (p[0] + by[0], p[1] + by[1], p[2] + by[2] + made(-by[3]))
    cells = [((y, z, x), 'redstone' if k != 'Glue' else 'glue') for k, y, z, x in d['cells']]; pistons = [(tuple(p['at']), p['pull']) for p in d['pistons']]
    ax = fig.add_subplot(rows, 2, 2 * row + 1, projection='3d'); cubes(ax, [(p, '#b9d7a0' if k == 'glue' else '#c8102e', 1) for p, k in cells] + [(p, '#8a6d3b' if not pull else '#4f9a4f', 1) for p, pull in pistons]); ax.set_title(title, fontsize=11, loc='left')
    steps = [(*s['to'], s['x'], s['lag']) for s in d['steps']]; add = lambda a, b, n: (a[0] + n * b[0], a[1] + n * b[1], a[2] + n * b[2], a[3] + n * b[3]); blocks, seen = [], set()
    for k in sorted(itertools.product(range(-3, 4), repeat=len(steps)), key=lambda k: sum(map(abs, k))):
        by = (0, 0, 0, 0)
        for n, s in zip(k, steps): by = add(by, s, n)
        by = (by[0], by[1], by[2] - m * (by[3] // c), by[3] % c)
        if by in seen or max(abs(by[0]), abs(by[1])) > 4 or abs(by[2]) > 9: continue
        seen.add(by); colour = COLOURS[len(seen) % len(COLOURS)]; blocks += [(place(by, p), colour if kind == 'glue' else '#c8102e', 1) for p, kind in cells]
        blocks += [(q, '#9a9a94', 1) for p, _ in pistons for q in [place(by, p)]]
    ax = fig.add_subplot(rows, 2, 2 * row + 2, projection='3d'); inside = [b for b in blocks if max(abs(b[0][0]), abs(b[0][1])) <= 4 and -5 <= b[0][2] <= 8]; cubes(ax, inside)
if __name__ == '__main__':
    out, *what = sys.argv[1:]; fig = plt.figure(figsize=(11, 3.3 * len(what)))
    for row, w in enumerate(what):
        title, rest = w.split('='); file, pulls = rest.rsplit(':', 1); d = min((json.loads(l) for l in open(file) if f'"pulls":{pulls}' in l), key=lambda d: d['pl']); d.setdefault('word', '10' * d['moves'] + '0' * (d['cycle'] - 2 * d['moves'])); draw(fig, row, len(what), f"{title}: PL{d['pl']}", d)
    fig.subplots_adjust(0, 0, 1, .97, .02, .08); fig.savefig(out, dpi=80)
