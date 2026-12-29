"""Moves weight forward from any back: forward.py OUT ROUNDS [BEAM 3] [EACH 5] [STEPS 12000] BACKS.. (names in backs.py, or files .t). Env CONTROL=1: random changes as in breed.py instead, the same number of builds; SPEED=3/10.
One step: a segment that is one of the heaviest gives a move away, or gets one from somebody else, but only to one further forward or beside it (never backwards), or a new segment in front takes it. All such steps are asked of the estimate, the EACH of least `burden` are built, the BEAM lightest go on (so it may get heavier for a while).
Every build is a line in OUT.jsonl with the graph, its parent, the reason, and the level before and after."""
import collections, itertools, json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
EXE = os.path.abspath(os.path.join(ROOT, 'target/release', os.environ.get('GC', 'graph-construct.exe')))
THINK = float(os.environ.get('THINK', 4))  # seconds to ask the estimate about the steps from one graph
def places(unit, copies):
    """Where every segment of the unit is along x, if each push and pull wants 2.7 blocks between its two. Copies are at the same x."""
    words, made = unit; n = len(words); A, y = [np.ones(n)], [0]
    for (v, _), (how, s) in made.items():
        s = s[1] if isinstance(s, tuple) else s
        r = np.zeros(n); r[v] += 1; r[s] -= 1; A.append(r); y.append(2.7 if how == 'push' else -2.7)
    return np.linalg.lstsq(np.array(A), np.array(y), rcond=None)[0]
def steps(S, inner, loads):
    """(reason, inner graph) for every step forward or sideways."""
    out = {}
    for copies, ticks, unit in ([S.fold(inner)] if S.fold(inner)[0] == 1 else [S.fold(inner), (1, 0, S.first(1, inner))]): one_way(S, copies, ticks, unit, loads, out)
    return list(out.values())
def one_way(S, copies, ticks, unit, loads, out):
    """The same for changes that all copies get."""
    words, made = unit; n = len(words); load = [max(loads[v::n]) for v in range(n)]; x = places((words, made), copies); top = max(load)
    word = lambda b, s: S.later(words[s], b * ticks)
    def put(reason, words, made):
        g = S.unfold(copies, ticks, (words, made)); T = graphs.text(S.graph(g))
        if T not in out: out[T] = (reason, g)
    fits = lambda how, v, s: 0 < (x[v] - x[s]) * (1 if how == 'push' else -1) < 9
    for h in (i for i in range(n) if load[i] >= top - (top > 1)):
        jobs = collections.defaultdict(list); [jobs[v, how, b].append(t) for (v, t), (how, (b, s)) in made.items() if s == h]
        for (v, how0, b0), ts in jobs.items():
            groups = [[t] for t in ts] + ([ts] if len(ts) > 1 else [])
            for g in groups:
                # Who else can make all of these moves, not behind the one that makes them now.
                for how in ('push', 'pull'):
                    for b, s in itertools.product(range(copies), range(n)):
                        if s == h or (b, s) == (0, v) or load[s] >= load[h] or x[s] < x[h] - .5 or not fits(how, v, s): continue
                        if all(t in S.by[how][word(b, s), words[v]] for t in g): m = dict(made); m.update({(v, t): (how, (b, s)) for t in g}); put(f'{copies} x ' * (copies > 1) + f'{"to" if x[s] > x[h] + 1 else "beside"}: {len(g)} {how0} of heavy {h} on {v} to a {how} by {s}', words, m)
                # A new segment in front, pushed by a light one.
                for w in S.plain:
                    if not all(t in S.by['pull'][w, words[v]] for t in g): continue
                    pushers = [(b, s) for b in range(copies) for s in range(n) if set(S.moves(w)) <= S.by['push'][word(b, s), w] and x[s] > x[v] - 1.5]
                    for b, s in sorted(pushers, key=lambda p: load[p[1]])[:4]: m = dict(made); m.update({(n, t): ('push', (b, s)) for t in S.moves(w)}); m.update({(v, t): ('pull', (0, n)) for t in g}); put(f'{copies} x ' * (copies > 1) + f'new: {len(g)} {how0} of heavy {h} on {v} to a pull by a new one in front of {s}', words + [w], m)
        for t in S.moves(words[h]):
            how0, (b0, s0) = made[h, t]
            for how in ('push', 'pull'):
                for b, s in itertools.product(range(copies), range(n)):
                    if (b, s) in ((0, h), (b0, s0)) or load[s] > top - 1 or x[s] < x[s0] - .5 or not fits(how, h, s) or t not in S.by[how][word(b, s), words[h]]: continue
                    m = dict(made); m[h, t] = (how, (b, s)); put(f'{copies} x ' * (copies > 1) + f'gets: heavy {h} moved by a {how} of {s}, not a {how0} of {s0}', words, m)
def name(S, inner): return json.dumps([list(inner[0]), sorted([v, t, how, s] for (v, t), (how, s) in inner[1].items())])
class Run:
    def __init__(self, S, out, each, size): self.S, self.out, self.each, self.size, self.lock, self.seen = S, out, each, size, threading.Lock(), set(); os.makedirs(out + '.d', exist_ok=True); self.log = open(out + '.jsonl', 'a'); self.count = 0; self.pool = ThreadPoolExecutor(13)
    def build(self, inner, how, parent, before, back, seed=1):
        g = self.S.graph(inner); 
        with self.lock: self.count += 1; k = self.count
        path = f'{self.out}.d/{back}_{os.getpid()}_{k}'; l = graphs.build(EXE, g, self.size, seed, path, 1)
        y = next_step.level(l) if l else None
        with self.lock: self.log.write(json.dumps(dict(words=g[0], a=[[v, kind, s, c] for (v, kind, s), c in sorted(g[1].items())], loads=l, steps=self.size * len(g[0]) // 10, how=how, parent=parent and [parent[0], sorted([v, t, h, s] for (v, t), (h, s) in parent[1].items())], inner=[list(inner[0]), sorted([v, t, h, s] for (v, t), (h, s) in inner[1].items())], before=before, level=y, back=back, flyer=path + '.flyer')) + '\n'); self.log.flush()
        return y, l, inner, path + '.flyer', how
    def ask(self, inner): e = graphs.estimate(EXE, self.S.graph(inner)); return e['burden'] if e else 1e9
    def go(self, inner, back, rounds, beam, control=False):
        rng = random.Random(int(os.environ.get('SEED', 1))); first = self.build(inner, 'start', None, None, back)
        if first[0] is None: print(back, 'cannot be built'); return None
        best, front, path = first, [(first, [])], []
        for r in range(rounds):
            todo = []
            for (y, l, g, f, how), way in front:
                if control: new = {name(self.S, c): ('random', c) for c in (self.S.child(g, rng, l) for _ in range(150)) if c and graphs.whole(self.S.graph(c))}.values()
                else: new = [s for s in steps(self.S, g, l) if graphs.whole(self.S.graph(s[1]))]
                new = [s for s in new if name(self.S, s[1]) not in self.seen]; rng.shuffle(new); end = time.time() + THINK; burden = list(self.pool.map(lambda s: self.ask(s[1]) if time.time() < end else 1e9, new)); order = [i for i in sorted(range(len(new)), key=lambda i: burden[i])[:self.each] if burden[i] < 1e9]
                for i in order:
                    if (k := name(self.S, new[i][1])) not in self.seen: self.seen.add(k); todo.append((new[i], y, way, g))
            if not todo: break
            got = list(self.pool.map(lambda j: self.build(j[0][1], j[0][0], j[3], j[1], back), todo)); got = [(g, way + [(round(g[0], 2), g[4])]) for g, (_, _, way, _) in zip(got, todo) if g[0] is not None]
            front = sorted(got, key=lambda x: x[0][0])[:beam]
            if front and front[0][0][0] < best[0] - 1e-9: best, path = front[0]
            print(f'  {back} round {r + 1}: {len(todo)} built, best now {front[0][0][0] if front else 99:.2f}, best ever {best[0]:.2f}', flush=True) if os.environ.get('LOUD') else None
        print(f'{back:22} {len(inner[0]):2} segments start {first[0]:5.2f} -> {best[0]:5.2f} with {len(best[2][0])} segments' + ''.join(f'\n      {y:5.2f} {h}' for y, h in path) + f'\n      {best[3]}', flush=True); return best
if __name__ == '__main__':
    out, rounds, rest = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; nums = []
    while rest and rest[0].isdigit(): nums.append(int(rest.pop(0)))
    beam, each, size = (nums + [3, 5, 12000][len(nums):]); m, c = map(int, os.environ.get('SPEED', '4/12').split('/')); S = graphs.Space(EXE, m, c); run = Run(S, out, each, size)
    import backs
    if os.environ.get('CONTROL') == 'law': import law; S = run.S = law.Law(EXE, m, c)
    for b in rest or list(backs.ALL):
        inner = S.inner(graphs.parse(open(b).read())) if b.endswith('.t') else backs.make(S, b)
        run.go(inner, os.path.basename(b).replace('.t', ''), rounds, beam, bool(os.environ.get('CONTROL')))
