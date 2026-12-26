"""Roots that are only pulled, and every segment after them moved by the same rule: rules.py EXE MOVES CYCLE LONG MINUTES [BUILD]
The chains are those of roots.py (a push comes from the segment before, which starts 4 ticks later). A rule says which moves are pulled instead, and from how far in front: {move: places ahead}. Where nobody is that far ahead, the push makes the move too. All rules with up to half of the moves pulled are estimated, then the lightest BUILD
rules (12) are built and as many at random, so that we see how far the estimate can be trusted. Everything goes to out/rules.jsonl, with the graph."""
import itertools, json, math, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
def starts(C, long): count = 1 if C % 2 else math.gcd(4, C) // 2; return [[(2 * r - 4 * i) % C for i in range(long)] for r in range(max(1, count))]
def ahead(C, S, r, i, move, nth):
    """The segment that can pull this move of segment i of chain r: the nth nearest in front, of any chain."""
    return next(itertools.islice(((q, j) for j in range(i, len(S[0])) for q in range(len(S)) if (q, j) != (r, i) and (S[q][j] - S[r][i] - 2 * move) % C == 0), nth, None), None)
def graph(m, C, long, rule, root):
    """root: who pulls the root of each chain."""
    S = starts(C, long); at = lambda q, j: q * long + j; words = [''.join('1' if (t - s) % C in range(0, 2 * m, 2) else '0' for t in range(C)) for c in S for s in c]; arrows = {}
    def add(v, kind, s, n=1): arrows[v, kind, s] = arrows.get((v, kind, s), 0) + n
    for r in range(len(S)):
        for i in range(long):
            pulled = {k: ahead(C, S, r, i, k, n) for k, n in (rule if i else root[r])}; pulled = {k: p for k, p in pulled.items() if p}
            for p in pulled.values(): add(at(r, i), 'pull', at(*p))
            if i and len(pulled) < m: add(at(r, i), 'push', at(r, i - 1), m - len(pulled))
            if not i and len(pulled) < m: return None
    return words, arrows
def rules(m, far): return [tuple(zip(K, n)) for q in range(m // 2 + 1) for K in itertools.combinations(range(1, m + 1), q) for n in itertools.product(range(far), repeat=q)]
def main():
    exe, m, C, long = os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:5]); minutes = float(sys.argv[5]); number = int(sys.argv[6]) if len(sys.argv) > 6 else 12; end = time.time() + 60 * minutes; rng = random.Random(1); out = os.path.join(here, 'out'); graphs = {}
    for rule in rules(m, 2):
        for near in range(2):
            g = graph(m, C, long, rule, [tuple((k, near) for k in range(1, m + 1))] * len(starts(C, long)))
            if g: graphs[json.dumps([rule, near])] = g
    names = list(graphs); rng.shuffle(names)
    with ThreadPoolExecutor(5) as pool: said = {n: e for n, e in zip(names, pool.map(lambda n: screen.estimate(exe, graphs[n]) if time.time() < end - 40 * minutes else None, names)) if e}
    good = sorted((n for n in said if said[n] < 900), key=said.get); print(f'{10 * m / C:.2f} bps, {len(graphs[names[0]][0])} segments: {len(names)} rules, {len(said)} estimated, {len(good)} possible; lightest', [round(said[n], 1) for n in good[:5]], flush=True)
    todo = good[:number] + rng.sample(good[number:], min(number, len(good) - number)); todo = [n for pair in itertools.zip_longest(todo[:number], todo[number:]) for n in pair if n]
    def one(n):
        if time.time() > end: return n, None
        f = os.path.join(out, f'u{m}_{C}_{long}_{names.index(n)}'); l = screen.build(exe, graphs[n], 20000, 1, f)
        with open(os.path.join(out, 'rules.jsonl'), 'a') as log: log.write(json.dumps(dict(name=f'rule {n}', moves=m, cycle=C, long=long, said=said[n], seed=1, loads=l, worth=screen.worth(l) if l else None, text=screen.text(graphs[n]), flyer=os.path.basename(f) + '.flyer')) + '\n')
        return n, l
    with ThreadPoolExecutor(3) as pool: got = [(n, l) for n, l in pool.map(one, todo) if l]
    for n, l in sorted(got, key=lambda g: screen.worth(g[1]))[:8]: print(f'   said {said[n]:.1f} built {screen.worth(l):.2f} PL{max(l)}', 'lightest' if n in good[:number] else 'random', n, ' '.join(map(str, l)))
    print('   built', len(got), 'of', len(todo), flush=True)
if __name__ == '__main__': main()
