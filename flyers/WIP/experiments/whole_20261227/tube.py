"""N2, only pulled except at the front: four chains around a tube. tube.py LEVELS STEPS SEEDS [WRAPS] [PUSHED]
Segment (c, i) is number i of chain c and begins 2c + 4i ticks after (0, 0). Its last move is pulled by (c, i + 1), its first by (c + 1, i), so by its neighbour.
WRAP 0: (3, i) is pulled by (0, i), a closed ring at every level. WRAP 2: by (0, i + 2), a double helix, no loop at all.
Only the front has nobody in front: there the segment behind, (c, i - 1), pushes. PUSHED: 0 = only what nobody can pull, 1 = the whole last level.
The back needs nobody. Prints the loads per level, from the back; all PLs are of the whole flyer."""
import collections, sys; from paths import *
def text(levels, wrap, pushed=0):
    at = lambda c, i: 4 * i + c; arrows = collections.Counter()
    for i in range(levels):
        for c in range(4):
            first = (c + 1, i) if c < 3 else (0, i + wrap); last = (c, i + 1)
            for s in (first, last):
                if s[1] < levels and not (pushed and i == levels - 1): arrows[at(c, i), 'pull', at(*s)] += 1
                else: arrows[at(c, i), 'push', at(c, i - 1)] += 1
    words = ['word ' + ''.join('1' if (t - 2 * c - 4 * i) % 8 in (0, 2) else '0' for t in range(8)) for i in range(levels) for c in range(4)]
    return '\n'.join(words + [f'arrow {v} {w} {s} {x}' for (v, w, s), x in arrows.items()]) + '\n'
if __name__ == '__main__':
    levels, steps, seeds = map(int, sys.argv[1:4]); wraps = sys.argv[4] if len(sys.argv) > 4 else '02'; kinds = sys.argv[5] if len(sys.argv) > 5 else '01'; jobs = []
    for w in wraps:
        for p in kinds:
            name = f'{HERE}/out/tube{levels}_w{w}_p{p}'; open(name + '.t', 'w').write(text(levels, int(w), int(p))); jobs += [(w, p, name, s) for s in range(1, seeds + 1)]
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 6))) as pool: got = list(pool.map(lambda j: dict(wrap=j[0], pushed=j[1], levels=levels, steps=steps, seed=j[3], loads=build(j[2], steps, j[3])), jobs))
    open(HERE + '/out/tube.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
    for w, p in sorted({(r['wrap'], r['pushed']) for r in got}):
        mine = [r for r in got if (r['wrap'], r['pushed']) == (w, p)]; print('wrap', w, 'pushed', p, 'failed', sum(not r['loads'] for r in mine))
        for r in sorted((r for r in mine if r['loads']), key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))))[:2]: print('  PL', max(r['loads']), ' | '.join(' '.join(map(str, r['loads'][k:k + 4])) for k in range(0, 4 * levels, 4)), flush=True)
