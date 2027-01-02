"""The user's graph (2027-01-01): two push and pull chains, each with its pistons in a chunk of its own, going up. Both pull the back A and both push the front I, and there the order of the chunks decides who is first.
  A is pulled by B and C, pushes B and C; B is pulled by D, pushes D; D is pulled by F, pushes F twice; F pushes I. C, E, G are the twins of B, D, F.
ladder.py timings : all words (2.5 bps) for which every arrow can be there.  ladder.py build PL SECONDS JOBS LEVELS WIDE BACK AHEAD [GLUE] : the blocks. LEVELS: how many pairs of twins (the graph above has 3). The lanes are
WIDE x 4, a level may have blocks from BACK places behind to AHEAD in front of where it is in the PL5 chain of middle_20261227 (steps of 3 and 1 in turn). GLUE: 1 for slime and 0 for honey, for each level or for each segment."""
import sys, itertools, json
from concurrent.futures import ThreadPoolExecutor
import fit, exact_layout as E
c = 8; even = [frozenset(w) for w in itertools.combinations(range(0, c, 2), 2)]; text = lambda w: ''.join('m' if t in w else '.' for t in range(c))
def one(kind, x, y):
    """The moves of y that a piston on x can make."""
    return {t for life in fit.ask(c, [text(y), text(x)], [0, 1], [f'L:{kind}:0:0+1'], 3, 1) for _, t in life.made}
def both(kind, x, y):
    """Can two of them, on x and its twin, make both moves of y, one each, whoever is first?"""
    return any(len(life.made) == 2 for life in fit.ask(c, [text(y), text(x), text(x)], [0, 2, 1], [f'L:{kind}:0:0+1', f'R:{kind}:0:0+2'], 3, 1, up=True))
def timings(jobs=10):
    todo = [(f, k, x, y) for f in (one, both) for k in ('push', 'pull') for x in even for y in even]
    with ThreadPoolExecutor(jobs) as pool: known = dict(zip([(f.__name__, *r) for f, *r in todo], pool.map(lambda q: q[0](*q[1:]), todo)))
    can = lambda k, x, y: known['one', k, x, y]; two = lambda k, x, y: known['both', k, x, y]
    def split(push, pull, y): return any({p, q} == set(y) for p in push for q in pull)  # one move each
    out = []
    for a, b, d, f, i in itertools.product([w for w in even if 0 in w], even, even, even, even):
        if two('pull', b, a) and split(can('push', a, b), can('pull', d, b), b) and split(can('push', b, d), can('pull', f, d), d) and can('push', d, f) == set(f) and two('push', f, i): out.append((a, b, d, f, i))
    return known, out
def build(pl, seconds, jobs, levels, wide, step, long, glue=None):
    """Segments: A, the twins of each level (2k - 1 and 2k), I. Each level moves 4 ticks after the one before."""
    n = 2 * levels + 2; level = lambda s: (s + 1) // 2; words = [text({0, 2} if level(s) % 2 == 0 else {4, 6}) for s in range(n)]; words[-1] = text({0, 2} if (levels + 1) % 2 == 0 else {4, 6})
    twins = [0, *[s + 1 if s % 2 else s - 1 for s in range(1, n - 1)], n - 1]; last = n - 1; asks = []
    def piston(kind, v, x, half='L'):  # power may come from anybody near, so a third segment is there as well
        for z in [s for s in range(n) if s not in (v, x) and abs(level(s) - level(v)) <= 2]: yield f'{half}:{kind}:0:{v}+{x}+{z}', {v, x}
    for v, x, kind, sides in ((0, 1, 'pull', 'LR'), (last, last - 2, 'push', 'LR'), (last, last - 2, 'push', 'RL')): asks.append(([f'{sides[0]}:{kind}:0:{v}+{x}', f'{sides[1]}:{kind}:0:{v}+{x + 1}'], {v, x, x + 1}))
    for s in range(1, last, 2):
        behind, front = max(0, s - 2), s + 2
        for one_, by in piston('push', s, behind):
            asks.append(([one_], by))
            if front == last: asks.append(([one_, one_], by))
        asks += [([one_], by) for one_, by in piston('pull', s, front)]  # also by the front, instead of a second push from behind: then everybody gives two moves and gets two
    with ThreadPoolExecutor(jobs) as pool: found = list(pool.map(lambda q: (q[1], fit.ask(c, words, twins, q[0], 4 if len(q[1]) > 2 else 3, 1, up=True)), asks))
    lives = {life.key: life for by, some in found for life in some if all(q[2] is None or q[2] in by for _, a, b in life.steps for q in (*a, *b))}; lives = list(lives.values())
    print(len(lives), 'lives:', {(s, t): sum((s, t) in x.made for x in lives) for s in (0, *range(1, last, 2), last) for t in sorted({0, 2} if words[s][0] == 'm' else {4, 6})}, flush=True)
    tracks = [E.Track(c, {t for t, k in enumerate(w) if k == 'm'}) for w in words]; z = (wide - 4) // 2; rooms = [(4 * (level(s) // 2) + 3 * (level(s) % 2) - step, 4 * (level(s) // 2) + 3 * (level(s) % 2) + long) for s in range(n)]
    options = [[int(g) for g in glue.split(',')]] if glue else [[1, *some] for some in itertools.product((0, 1), repeat=levels + 1)]
    for some in options:
        slime = [bool(some[s] if len(some) == n else some[level(s)]) for s in range(n)]
        d = fit.solve(c, tracks, twins, slime, list(lives), (-1 - z, 2 + z, -1, 2, rooms[0][0], rooms[-1][1]), pl, seconds, jobs, up=True, rooms=rooms)
        if d:
            name = f'out/ladder_{levels}_{pl}_' + ''.join(map(str, some)); open(name + '.json', 'w').write(json.dumps(d)); print('glue', some, 'loads at most', pl); return d, name
if __name__ == '__main__':
    if sys.argv[1] == 'build': build(*map(int, sys.argv[2:9]), *sys.argv[9:10])
    else:
        known, out = timings()
        print(len(out), 'timings'); [print(*map(text, w)) for w in out]
