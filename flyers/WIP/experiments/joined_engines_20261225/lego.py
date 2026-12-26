"""Engines as pieces (the user's idea), at any speed: a piece has gaps, segments that lack N moves, and plugs, segments that move something N times. lego.py EXE OUT MINUTES [--more] FLYER..
A plug fits where it moves at the same ticks as the segment that it stands in for, whatever the timing is. Families: `ring of K`: K copies of one engine in a circle, each fills the gap of the one before it; the copies may be turned against each other by any
number of ticks that comes out even after K of them. `A with B`: two engines exchange one arrow each. `B gives A`: B fills a gap of A for nothing in return. A gap is an arrow with all its moves, or one of them.
--more: rings with two gaps and two plugs: of every ring in OUT/log.jsonl the 14 best single exchanges, two at a time."""
import collections, itertools, os, sys
import screen
sign = {'push': '>', 'pull': '<'}
def ring(engine, K, turn, swaps):
    n = len(engine[0]); g = screen.join(*((engine, turn * c) for c in range(K)))
    for (v, k, s), x, m in swaps:
        for c in range(K): screen.give(g, v + n * c, k, s + n * c, x + n * ((c + 1) % K), m)
    return g
def engines(exe, files): return {os.path.basename(f)[:-6].replace('_segments', ''): screen.read(exe, f) for f in files}
def pieces(E):
    """All graphs with one connection: {'FAMILY: NAME': graph}, and what each ring is made of."""
    graphs, rings = {}, {}
    for a, (words, arrows) in E.items():
        n, C = len(words), len(words[0])
        for K in (2, 3):
            for turn in (t for t in range(C) if t * K % C == 0):
                for (v, k, s), m in arrows.items():
                    for x, many in itertools.product(range(n), sorted({m, 1}, reverse=True)):
                        if screen.later(words[x], turn) != words[s]: continue
                        name = f'{a} ring of {K}, {turn} ticks: {x} for {s}{sign[k]}{v}, {many} of {m}'; g = ring(E[a], K, turn, [((v, k, s), x, many)])
                        if screen.whole(g): graphs[name] = g; rings[name] = (a, K, turn, ((v, k, s), x, many))
    for (a, A), (b, B) in itertools.product(E.items(), repeat=2):
        n, C = len(A[0]), len(A[0][0])
        if len(B[0][0]) != C or B[0][0].count('1') != A[0][0].count('1'): continue  # not the same speed
        for turn in range(C):
            words, _ = screen.join((A, 0), (B, turn))
            for (v, k, s), m in A[1].items():
                for x in range(len(B[0])):
                    if words[x + n] != words[s]: continue
                    g = screen.join((A, 0), (B, turn)); screen.give(g, v, k, s, x + n, m); graphs[f'{b} gives {a}: {x} for {s}{sign[k]}{v}, {turn} ticks'] = g
                    if a < b:
                        for (w, l, y), o in B[1].items():
                            if y == x and o == m: g = screen.join((A, 0), (B, turn)); screen.give(g, v, k, s, x + n, m); screen.give(g, w + n, l, x + n, s, m); graphs[f'{a} with {b}: {s}{sign[k]}{v} and {x}{sign[l]}{w}, {turn} ticks'] = g
    return {name: g for name, g in graphs.items() if screen.whole(g)}, rings
def main():
    more = '--more' in sys.argv; args = [a for a in sys.argv if a != '--more']; exe, out, minutes = os.path.abspath(args[1]), args[2], float(args[3]); E = engines(exe, args[4:]); graphs, rings = pieces(E)
    if more:
        got = collections.defaultdict(list); [got[r['name']].append(screen.worth(r['loads'])) for r in screen.rows_of(os.path.join(out, 'log.jsonl')) if r['loads'] and r['name'] in rings]
        families = collections.defaultdict(list); [families[name.split(':')[0]].append(name) for name in sorted(got, key=lambda g: sum(got[g]) / len(got[g]))]; graphs = {}
        for family, names in families.items():
            for one, two in itertools.combinations(names[:14], 2):
                if rings[one][3][0] != rings[two][3][0]: graphs[f'{family} twice: {one.split(": ")[1]} and {two.split(": ")[1]}'] = ring(E[rings[one][0]], *rings[one][1:3], [rings[one][3], rings[two][3]])
    print(dict(collections.Counter(g.split(':')[0] for g in graphs))); screen.run(exe, out, minutes, graphs)
if __name__ == '__main__': main()
