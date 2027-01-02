"""New backs around the double pull, for any speed that has one: hand.py EXE OUT MINUTES JOBS --speed 4/13 [--think S] [--per N] [--steps N] [--twice P] [--size LOW HIGH]
Walks over the possible links instead of drawing numbers: a ladder is a row of segments of which every one is pushed by the one behind and pulled by the one in front, and for each pair of start times it is known which links can follow. On the back stand one to three ladders, or a trunk that forks.
Then all ways in which segments of these ladders can pull the back together are looked up, those with two double pulls first. The estimate says which are best; the PER best of each design are built, then again the lightest of each with more steps. OUT/log.jsonl is like one of breed.py."""
import argparse, collections, itertools, json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
class Links:
    def __init__(self, space, light=()):
        # Links between the start times of LIGHT (word, step): those of ladders that are known to be light.
        turn = lambda w, d: w[-d % len(w):] + w[:-d % len(w)]
        self.light = {(space.number[turn(w, d)], space.number[turn(w, d - s)]) for w, s in light for d in range(len(w))}
        self.space, n = space, len(space.words); push, pull = space.by['push'], space.by['pull']; self.moves = [frozenset(space.moves(w)) for w in range(n)]; self.push = collections.defaultdict(list); self.pull = collections.defaultdict(list)
        for (x, v), t in push.items(): self.push[x].append((v, frozenset(t)))
        for (x, v), t in pull.items(): self.pull[v].append((x, frozenset(t)))
        self.can = {(x, v): frozenset(t) for (x, v), t in push.items()}; self.next = {}; self.last = {}
    def ends(self, x, v): return self.can[x, v] == self.moves[v]
    def after(self, x, v):
        """What can come in front of v when x pushes it: (segment, pulls). That one is pushed by v."""
        if (x, v) not in self.next:
            out = []
            for y, t in self.pull[v]:
                rest = self.moves[v] - t
                if (v, y) in self.can and rest <= self.can[x, v] and len(t | self.can[x, v]) == len(self.moves[v]): out += [(y, q) for q in range(len(rest and rest) and max(1, len(self.moves[v] - self.can[x, v])), len(t) + 1)]
            self.next[x, v] = out
        return self.next[x, v]
    def long(self, x, v, n):
        """Can a ladder go on for exactly n more segments after x -> v?"""
        if n == 0: return self.ends(x, v)
        if (x, v, n) not in self.last: self.last[x, v, n] = any(self.long(v, y, n - 1) for y, _ in self.after(x, v) if self.fine(v, y, n))
        return self.last[x, v, n]
    def fine(self, v, y, n):
        """The last two links may be anything, those before are of the light ones."""
        return n <= 2 or not self.light or (v, y) in self.light
    def ladder(self, rng, x, n, twice):
        """A random one of n segments on x: [(word, pulls that the one before gets from it)], the first gets 0."""
        ways = [v for v, _ in self.push[x] if self.long(x, v, n - 1)]
        if not ways: return None
        row = [(rng.choice(ways), 0)]; back = x
        for left in range(n - 2, -1, -1):
            v = row[-1][0]; ways = [(y, q) for y, q in self.after(back, v) if self.long(v, y, left) and self.fine(v, y, left + 1)]
            row.append(rng.choices(ways, [twice if q > 1 else 1 - twice for _, q in ways])[0]); back = v
        return row
def draw(links, rng, low, high, twice):
    """(design, graph) or None."""
    m = links.space.m; n = len(links.moves); root = rng.randrange(n); size = rng.randint(low, high) - 1; words, arrows, strands = [root], collections.Counter(), []
    def stand(on, row, trunk=False):
        made = []
        for i, (w, q) in enumerate(row):
            words.append(w); v = len(words) - 1; back = made[-1] if made else on; made.append(v)
            if q: arrows[back, 'pull', v] += q; arrows[back, 'push', made[-3] if i > 1 else on] -= q
            arrows[v, 'push', back] = m
        strands.append(made); return made
    shape = rng.choice(['one ladder', 'twins', 'twins', 'twins', 'fork', 'fork', 'three ladders'])
    parts = {'one ladder': 1, 'twins': 2, 'fork': 3, 'three ladders': 3}[shape]
    if size < 2 * parts: return None
    cuts = sorted(rng.sample(range(1, size // 1), parts - 1)) if parts > 1 else []; sizes = [b - a for a, b in zip([0] + cuts, cuts + [size])]
    if shape == 'fork':
        first = links.ladder(rng, root, sizes[0] + sizes[1], twice); 
        if not first: return None
        made = stand(0, first); k = sizes[0] - 1; side = links.ladder(rng, first[k][0], sizes[2], twice)
        if not side: return None
        stand(made[k], side)
    else:
        for z in sizes:
            row = links.ladder(rng, root, z, twice)
            if not row: return None
            stand(0, row)
    # Who pulls the back? Two double pulls if there are any, else as few pullers as possible.
    some = collections.defaultdict(list)
    for v in range(1, len(words)):
        t = links.space.by['pull'].get((words[v], root))
        if t: some[v] = frozenset(t)
    who = sorted(some)
    for k in range(1, m + 1):
        ways = [c for c in itertools.combinations(who, k) if frozenset().union(*(some[v] for v in c)) == links.moves[root]]
        if ways: break
    else: return None
    c = rng.choice(ways); left = set(links.moves[root]); got = collections.Counter()
    for v in sorted(c, key=lambda v: len(some[v])):
        take = some[v] & left if len(some[v] & left) < 2 or len(left) - 2 >= 0 else some[v] & left; got[v] = len(take); left -= take
    for v, x in got.items():
        if x: arrows[0, 'pull', v] = x
    near = lambda v: next(f'{"abc"[i]}{s.index(v) + 1}' for i, s in enumerate(strands) if v in s); pulls = ' '.join(sorted(f'{x}x' for x in got.values() if x))[::-1]
    return f'{shape}, back pulled {"+".join(map(str, sorted((x for x in got.values() if x), reverse=True)))}', ([links.space.words[w] for w in words], {a: x for a, x in arrows.items() if x > 0})
def think(job):
    exe, speed, seconds, seed, (low, high), twice, light = job; space = graphs.Space(exe, *speed); links = Links(space, light); rng = random.Random(seed); end = time.time() + seconds; found = collections.defaultdict(dict); tried = collections.Counter()
    while time.time() < end:
        d = draw(links, rng, low, high, twice); tried['drawn'] += 1
        if not d: continue
        tried['possible'] += 1; said = graphs.estimate(exe, d[1])
        if said and said.get('burden') is not None: found[d[0]][graphs.text(d[1])] = said['burden']
    return dict(found), tried
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
    add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('--speed', required=True); add('--think', type=float, default=60); add('--per', type=int, default=6); add('--steps', type=int, default=8000); add('--seed', type=int, default=1); add('--twice', type=float, default=.7); add('--light', nargs='*', default=[], help='WORD:STEP of ladders that are known to be light'); add('--size', type=int, nargs=2, default=[7, 13])
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); m, c = map(int, a.speed.split('/')); os.makedirs(a.out + '/flyers', exist_ok=True); began = time.time(); end = began + 60 * a.minutes; all_ = collections.defaultdict(dict); tried = collections.Counter(); rng = random.Random(a.seed)
    with ProcessPoolExecutor(a.jobs) as pool:
        for found, t in pool.map(think, [(a.exe, (m, c), a.think, f'{a.seed} {i}', a.size, a.twice, [(w.split(':')[0], int(w.split(':')[1])) for w in a.light]) for i in range(a.jobs)]): tried += t; [all_[k].update(v) for k, v in found.items()]
    print(dict(tried))
    for name in sorted(all_): print(f'{name}: {len(all_[name])}, least burden', *(f'{b:.1f}' for b in sorted(all_[name].values())[:3]), flush=True)
    jobs = sorted((i, b, text, name) for name, v in all_.items() for i, (b, text) in enumerate(sorted((b, t) for t, b in v.items())[:a.per])); best = {}; log = open(a.out + '/log.jsonl', 'a'); top = {}
    def one(job, steps):
        _, b, text, name = job
        if time.time() > end: return
        seed = rng.randrange(10 ** 6); path = f'{a.out}/flyers/{seed}'; t = time.time()
        try: loads = graphs.build(a.exe, graphs.parse(text), steps, seed, path, builders=1, seconds=min(300, max(1, end - t)))
        except Exception: return
        if not loads: return
        level = float(next_step.level(loads)); log.write(json.dumps(dict(name='hand', design=name, moves=m, cycle=c, size=len(loads), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - t, 2), burden=b, text=text, flyer=f'{seed}.flyer')) + '\n'); log.flush(); best[job] = min(level, best.get(job, 99))
        if level < top.get(name, 99): top[name] = level; print(f'{(time.time() - began) / 60:.1f} min {name}: {level:.2f}, {len(loads)} segments, burden {b:.1f}, {steps} steps: {" ".join(map(str, loads))} {seed}', flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(lambda j: one(j, a.steps), jobs)); steps = a.steps
        while time.time() < end and best:
            steps *= 3; seen = collections.Counter(); again = []
            for j in sorted(best, key=best.get):
                seen[j[3]] += 1
                if seen[j[3]] <= 2: again += [j, j]
            list(pool.map(lambda j: one(j, steps), again))
    print('lightest per design:'); [print(f'  {v:.2f} {k}') for k, v in sorted(top.items(), key=lambda x: x[1])]
if __name__ == '__main__': main()
