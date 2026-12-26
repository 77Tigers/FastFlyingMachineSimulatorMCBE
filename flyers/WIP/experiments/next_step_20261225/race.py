"""Races between ways to choose the next step, replayed from what record.py wrote: race.py STEPS.jsonl RACES [SECONDS]
A race: some graphs of one speed, and so many seconds. A way says what to do next: build one more flyer of a graph, or give a flyer its next stage of polishing. What comes out is what was recorded for that flyer, in another order in every race. The PL of the lightest flyer counts, at the end and on the way.
The beliefs of the new score are learned from other speeds only, so nothing in a race was seen before."""
import collections, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "joined_engines_20261225"))
import chances, screen as flyers
def stages_of(rows): return [next((r['given'] for r in rows if r['stage'] == s and 'given' in r), chances.OLD.get(s)) for s in range(1, 1 + max(r['stage'] for r in rows))]
STAGES = stages_of(flyers.rows_of(sys.argv[1])) if len(sys.argv) > 2 else []; LAST = len(STAGES)
class Track:
    def __init__(self, rows, graphs, rng):
        self.steps = {g: collections.defaultdict(dict) for g in graphs}; [self.steps[r['graph']][r['seed']].__setitem__(r['stage'], r) for r in rows if r['graph'] in self.steps]
        self.order = {}; self.seconds = {}
        for g in graphs:
            full = [s for s, st in self.steps[g].items() if len(st) == LAST + 1 or 0 in st and not st[0]['loads']]; self.order[g] = [full[i] for i in rng.permutation(len(full))]; self.seconds[g] = float(np.median([st[0]['seconds'] for st in self.steps[g].values() if 0 in st]))
        self.at, self.open = {g: 0 for g in graphs}, []
    def can_build(self, g): return self.at[g] < len(self.order[g])
    def build(self, g): s = self.order[g][self.at[g]]; self.at[g] += 1; return s, self.steps[g][s][0]['loads'], self.seconds[g]
    def polish(self, g, seed, stage): return self.steps[g][seed][stage]['loads'], STAGES[stage - 1]
def full(l): return max(l) + sum(1.6 ** (x - max(l)) for x in l) / 1e3
def by_rule(value):
    """The factory: 1 in 3 goes on to the next stage, the best by `value`; new flyers of all graphs in turns."""
    class Way:
        def __init__(self, graphs, guess, rng): self.graphs, self.pool, self.many = graphs, [], collections.Counter()
        def next(self, track):
            for s in range(LAST, 0, -1):
                ready = [f for f in self.pool if f[2] == s - 1]
                if ready and self.many[s] < self.many[s - 1] / 3 - .5: return ('polish', min(ready, key=lambda f: value(f[3])))
            can = [g for g in self.graphs if track.can_build(g)]
            if can: return ('build', min(can, key=lambda g: track.at[g]))
            ready = [f for f in self.pool if f[2] < LAST]; return ('polish', min(ready, key=lambda f: value(f[3]))) if ready else None
        def built(self, g, seed, loads, seconds): self.pool.append([g, seed, 0, loads]); self.many[0] += 1
        def polished(self, f, loads, seconds): f[2] += 1; f[3] = loads; self.many[f[2]] += 1
    return Way
class Only:
    """New flyers in turns, nothing else."""
    def __init__(self, graphs, guess, rng): self.graphs = graphs
    def next(self, track): can = [g for g in self.graphs if track.can_build(g)]; return ('build', min(can, key=lambda g: track.at[g])) if can else None
    def built(self, *a): pass
def by_score(price, belief):
    class Way:
        def __init__(self, graphs, guess, rng): self.G = {g: chances.Graph(guess.get(g), belief) for g in graphs}; self.pool, self.rng, self.known = {g: [] for g in graphs}, rng, {}
        def next(self, track):
            best = (1e9, None)
            for g, G in self.G.items():
                if self.known.get(g, (None,))[0] != G.version:
                    open_ = [f for f in self.pool[g] if f[2] < LAST]; new = G.new_score(TIMES, price, self.rng); old = G.scores([f[3] for f in open_], [LEFT[f[2]] for f in open_], price) if open_ else []; i = int(np.argmin(old)) if open_ else 0
                    self.known[g] = (G.version, new, float(old[i]) if open_ else 1e9, open_[i] if open_ else None)
                _, new, old, f = self.known[g]
                if track.can_build(g) and new < best[0]: best = (new, ('build', g))
                if old < best[0]: best = (old, ('polish', f))
            return best[1]
        def built(self, g, seed, loads, seconds): self.pool[g].append([g, seed, 0, self.G[g].built(loads, seconds)])
        def polished(self, f, loads, seconds): f[2] += 1; f[3].saw(seconds, loads)
    return Way
TIMES = [float(x) for x in np.cumsum(STAGES)]; LEFT = {s: ([float(x) for x in np.cumsum(STAGES[s:])] * LAST)[:LAST] for s in range(LAST)}
def by_speed(belief):
    """The score as PL per second below the best flyer so far: no price."""
    class Way(by_score(0, belief)):
        def next(self, track):
            tops = [f[3].top for L in self.pool.values() for f in L]; best = min(tops) if tops else 3 + max(max(G.guess) for G in self.G.values() if G.guess); pick = (-1, None)
            world = dict(best=best, tried=sum(len(G.flyers) >= 3 for G in self.G.values())) if tops else {}
            for g, G in self.G.items():
                if G.world != world: G.world, G._both = world, None; self.known.pop(g, None)
                key = (G.version, best)
                if self.known.get(g, (None,))[0] != key:
                    open_ = [f for f in self.pool[g] if f[2] < LAST]; old = [G.speeds([f[3]], LEFT[f[2]], best)[0][0] for f in open_]; i = int(np.argmax(old)) if open_ else 0; self.known[g] = (key, G.new_speed(TIMES, best, self.rng), old[i] if open_ else -1, open_[i] if open_ else None)
                _, new, old, f = self.known[g]
                if track.can_build(g) and new > pick[0]: pick = (new, ('build', g))
                if old > pick[0]: pick = (old, ('polish', f))
            return pick[1]
    return Way
def race(way, rows, graphs, guess, seconds, seed, marks):
    track, w, now, best, line = Track(rows, graphs, np.random.default_rng(seed)), way(graphs, guess, np.random.default_rng(seed)), 0.0, 99, []
    while now < seconds:
        do = w.next(track)
        if do is None: break
        if do[0] == 'build': s, loads, t = track.build(do[1])
        else: loads, t = track.polish(do[1][0], do[1][1], do[1][2] + 1)
        now += t
        while len(line) < len(marks) and marks[len(line)] < now: line.append(best)
        if now > seconds: break
        if do[0] == 'build':
            if loads: w.built(do[1], s, loads, t)
        else: w.polished(do[1], loads, t)
        if loads: best = min(best, max(loads))
    return line + [best] * (len(marks) - len(line))
def some_races(job):
    path, s, belief, numbers, seconds, marks, G = job; rows, guess = flyers.rows_of(path), json.load(open(path[:-6] + '_guess.json')) if os.path.exists(path[:-6] + '_guess.json') else {}; got = collections.defaultdict(list)
    ways = {'only build': Only, 'factory, PL then all': by_rule(full), 'factory, worth': by_rule(flyers.worth), **{f'score, {p} PL per hour': by_score(p / 3600, belief) for p in (20,)}, 'speed below the best': by_speed(belief)}
    for i in numbers:
        some = list(np.random.default_rng(1000 + i).choice(G, size=min(len(G), 1 + i % 4), replace=False)); [got[n].append((i, race(w, rows, some, guess, seconds, i, marks))) for n, w in ways.items()]
    return s, dict(got)
def main():
    path, races = sys.argv[1], int(sys.argv[2]); rows = flyers.rows_of(path); seconds = float((sys.argv[3:] or [600])[0]); marks = [seconds / 8, seconds / 4, seconds / 2, seconds * .999]; jobs = []
    speed = {r['graph']: r['speed'] for r in rows}; sets = collections.defaultdict(list); [sets[s].append(g) for g, s in speed.items()]; whole = collections.Counter(r['graph'] for r in rows if r['stage'] == LAST); print({s: {g[:26]: whole[g] for g in G} for s, G in sets.items()})
    for s, G in sorted(sets.items()):
        G = [g for g in G if whole[g] >= 4]; others = [r for r in rows if r['speed'] != s]
        if G: belief = chances.learn(others) if len({r['graph'] for r in others}) > 2 else chances.BELIEF; print(s, 'rates learned from other speeds: faster or slower', dict(zip(np.round(belief.other, 1).tolist(), np.round(belief.how, 2).tolist())), flush=True); jobs += [(path, s, belief, range(j, races, 4), seconds, marks, G) for j in range(4)]
    got = collections.defaultdict(lambda: collections.defaultdict(dict))
    with ProcessPoolExecutor(4) as pool:
        for s, one in pool.map(some_races, jobs): [got[s][n].update(dict(L)) for n, L in one.items()]
    print('mean PL of the best flyer after', [round(m) for m in marks], 'seconds, and against the factory with worth'); total = collections.defaultdict(list)
    for s in [*got, 'all']:
        T = {n: np.array([L[i] for i in sorted(L)], float) for n, L in got[s].items()} if s != 'all' else {n: np.concatenate(L) for n, L in total.items()}
        for n, L in T.items():
            if s != 'all': total[n].append(L)
            d = L - T['factory, worth']; print(f'{s:5} {n:24}', ' '.join(f'{x:6.2f}' for x in L.mean(0)), '|', ' '.join(f'{x:+.2f}+-{e:.2f}' for x, e in zip(d.mean(0), d.std(0) / len(d) ** .5)))
if __name__ == '__main__': main()
