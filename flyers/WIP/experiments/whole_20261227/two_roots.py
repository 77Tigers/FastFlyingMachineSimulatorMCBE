"""Two roots, each with its own ladder, the second OFFSET ticks later (idea of the user): two_roots.py MOVES/CYCLE OFFSET LENGTH_A LENGTH_B WINDOW KEEP OUT_PREFIX
Segment k of a ladder starts 4 ticks before k - 1, is pushed by it for all moves but one and pulled by k + 1 for that one. A root is pulled for move i by any segment that starts 2 (i + 1) ticks later, of its own or the other ladder, among the first WINDOW: all choices, sorted by strain, then by the estimate with strain; writes the best KEEP."""
import itertools, math, sys; from thin import graphs, EXE, loop, partners; from evolve import then; from strain import strain
sp, off, la, lb, window, keep, out = sys.argv[1], *map(int, sys.argv[2:7]), sys.argv[7]; S = graphs.Space(EXE, *map(int, sp.split('/'))); m, c = S.m, S.cycle
start = [(-4 * k) % c for k in range(la)] + [(off - 4 * k) % c for k in range(lb)]; words = [''.join('1' if (t - s) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for s in start]; at = [S.number[w] for w in words]; base = {}
for first, length in ((0, la), (la, lb)):
    for k in range(first + 1, first + length):
        last = k + 1 == first + length; ticks = [(start[k] + 2 * i) % c for i in range(m)]; pull = [t for t in ticks if not last and t in S.by['pull'][at[k + 1], at[k]]]
        for t in ticks: base[k, t] = ('pull', k + 1) if pull and t == pull[-1] else ('push', k - 1)
near = [k for k in range(window) if k < la] + [la + k for k in range(window) if k < lb]; ways = []; keys = []
for r in (0, la):
    for t in S.moves(at[r]): keys.append((r, t)); ways.append([s for s in near if s != r and t in S.by['pull'][at[s], at[r]]])
print('who can pull each move of the roots:', dict(zip(keys, ways)))
some = []
for pick in itertools.product(*ways):
    if any(len(set(p)) < m for p in (pick[:m], pick[m:])): continue
    made = {**base, **{k: ('pull', s) for k, s in zip(keys, pick)}}; total, per, _ = strain(S, at, made, each=True); some.append((math.sqrt(total) + math.sqrt(per.max()), total, pick, made))
some.sort(key=lambda x: x[0]); got = []
for pay, total, pick, made in some[:150]:
    g = S.graph((at, made)); l = graphs.loads_of(EXE, g) if graphs.whole(g) else None
    if l: y = then(l); got.append((y[0] + .3 * y[1] + .35 * pay, y[0], total, pick, g, sorted((len(p) for p in partners(len(at), made)), reverse=True)[:8]))
got.sort(key=lambda x: x[0]); print(len(some), 'choices, whole and estimated', len(got))
for k, (y, e, total, pick, g, p) in enumerate(got[:keep]): open(f'{out}_{la}_{lb}_{off}_{k}.t', 'w').write(graphs.text(g)); print(round(y, 1), 'estimate', round(e, 1), 'strain', round(total), 'pullers', pick, 'partners', p)
