"""The chances and the score of NOTES.md. No push limit, no speed and no size is in here: only how many blocks are above a limit, and work in seconds.

Every block that is too heavy goes away with the chance 1 - exp(-rate x seconds). The rate has two parts: the one of the graph, and how much faster or slower this very flyer is (some hardly move at all). And every graph has a
floor, a PL that none of its flyers gets below. All of that is only known as chances on a grid, and every step that was made changes them."""
import collections, json, os
import numpy as np
RATE = np.linspace(np.log(1e-4), np.log(3.0), 16)  # log of the rate per second, for a graph
DEEP = 10  # so many push limits below the one of a flyer are looked at
class Belief:
    """What is believed of a graph before anything was built: made from all graphs that were seen (`learn`)."""
    def __init__(self, middle=-3.5, wide=1.2, other=(-6, -3, -1.5, -.7, 0, .7), how=(.15, .1, .15, .2, .25, .15), floor=.6):
        """floor: how much less likely every PL more is that the floor lies below the first flyer."""
        self.floor = floor ** np.arange(DEEP); self.floor /= self.floor.sum()
        self.prior = np.exp(-.5 * ((RATE - middle) / wide) ** 2); self.prior /= self.prior.sum(); self.other, self.how = np.array(other, float), np.array(how, float) / sum(how); self.rate = np.exp(RATE[:, None] + self.other[None, :])
BELIEF = Belief()
def counts(loads):
    """The blocks above every limit from the PL of a flyer down."""
    l = np.array(loads); return np.maximum(0, l[None, :] - (l.max() - np.arange(DEEP))[:, None]).sum(1).astype(float)
def reach(n, seconds, rate):
    """The chance to end at the PL of now, 1 less, 2 less, .. after so many seconds. n: `counts`, seconds: any shape that goes with n[..., 0]; the rates come first in the result."""
    gone = np.log(-np.expm1(-rate.reshape(rate.shape + (1,) * np.ndim(seconds)) * seconds) + 1e-300); at_most = np.exp(gone[..., None] * n); at_most[..., 0] = 1.0
    out = at_most.copy(); out[..., :-1] -= at_most[..., 1:]; return out
def floored(p, room):
    """The same chances if there is a floor `room` below the PL of now: what would get below ends at it. room: 0 to DEEP - 1 along a new last-but-one axis."""
    below = np.arange(DEEP) > np.maximum(0, room)[..., None]; out = np.where(below, 0.0, p[..., None, :]); at = np.minimum(np.maximum(0, room), DEEP - 1)
    out[..., np.arange(len(at)), at] += np.where(below, p[..., None, :], 0.0).sum(-1); return out
ERROR = {-2: .03, -1: .06, 0: .18, 1: .35, 2: .22, 3: .10, 4: .04, 6: .02}  # 508 graphs of estimate_20261225, one build each
class Graph:
    """What is known of a graph: rate and floor, as chances for all pairs (`both`)."""
    def __init__(self, guess, belief=BELIEF, build_seconds=5.0, error=ERROR, world=None):
        """guess: loads by the estimate, or None. error: how many PL heavier than that flyers get, and how often. world: {best: the lowest PL of all graphs, tried: how many graphs were
        tried well and did not get below it}, shared by all graphs of one speed."""
        self.world = {} if world is None else world; self.error, self.belief, self.guess, self.flyers, self.build_seconds, self.version = error, belief, guess, [], build_seconds, 0; self._both, self.base = None, None
    def built(self, loads, seconds):
        n = len(self.flyers); self.build_seconds = (self.build_seconds * (n + 1) + seconds) / (n + 2)
        if self.base is None: self.base = max(loads) + 1  # the floor is this minus 0, 1, 2, ..
        f = Flyer(self, loads); self.flyers.append(f); self.version += 1; self._both = None; return f
    def floors(self): return self.base - np.arange(DEEP)
    def both(self):
        if self._both is None:
            floor, below = self.belief.floor.copy(), self.floors() < self.world.get('best', -99)
            # So many graphs never got below the best PL of all: the chance that this one can is about 1 in that many and 2.
            can, may = floor[below].sum(), 1 / (self.world.get('tried', 0) + 2)
            if can > may: floor[below] *= may / can; floor[~below] *= (1 - may) / max(1e-12, 1 - can)
            l = np.log(self.belief.prior + 1e-300)[:, None] + np.log(floor + 1e-300)[None, :]
            # A build that is not below the lightest so far says that the floor may be there: with a lower one a tenth would be.
            if self.flyers: seen = min(f.first_top for f in self.flyers); l = l + np.where(self.floors() < seen, np.log(.9) * (len(self.flyers) - 1), 0.0)[None, :]
            for f in self.flyers: l = l + f.how_likely + np.where(self.floors() > min(f.first_top, f.top), -1e3, 0.0)[None, :]
            p = np.exp(l - l.max()); self._both = p / p.sum()
        return self._both
    def after(self, flyers, times):
        """The chances of every PL from the one of now down, for each flyer and each of its times."""
        n = np.array([f.n for f in flyers])[:, None, :]; p = reach(np.broadcast_to(n, (len(flyers), len(times[0]), DEEP)), np.array(times, float), self.belief.rate); out = []  # rate, other, flyer, time, limit
        for i, f in enumerate(flyers): out.append(np.einsum('rf,rof,rotfk->tk', self.both(), f.own, floored(p[:, :, i], f.top - self.floors())))
        return np.array(out)
    def scores(self, flyers, times, price):
        """The score of polishing for each of these flyers: the best of its times (one row per flyer). price: PL per second."""
        return np.array([f.top for f in flyers]) + edge(self.after(flyers, times), price * np.array(times, float)).min(1)
    def speeds(self, flyers, times, best):
        """PL per second that polishing is expected to gain below `best`, for each of these flyers: (the most of all times, that time)."""
        p = self.after(flyers, [times] * len(flyers)); top = np.array([f.top for f in flyers], float); gain = np.einsum('ftk,fk->ft', p, np.maximum(0, best - (top[:, None] - np.arange(DEEP)))) / np.array(times, float); i = gain.argmax(1); return gain[np.arange(len(i)), i], np.array(times)[i]
    def first(self, rng, samples=10):
        """What the next flyer from nothing may be: (flyers, chances). Taken from what came out before; with little of that also from the estimate, with its usual error."""
        some = [f.first for f in self.flyers]
        if len(some) > samples: some = [some[i] for i in rng.choice(len(some), samples, replace=False)]
        weight = [1.0] * len(some)
        # The next one may well be lighter than all so far: 1 PL away from one that was seen about a tenth as often as just like it (spread.py: 50 graphs, 698 builds).
        away = .1 + .1 / max(1, len(some)); some, weight = [[x + d for x in l] for l in some for d in (-1, 0, 1)], [w * (1.0 if d == 0 else away) for w in weight for d in (-1, 0, 1)]
        if len(self.flyers) < 3 and self.guess:
            for shift, how in self.error.items(): some.append([max(1, round(x + shift)) for x in self.guess]); weight.append(how)
        g = self
        if self.base is None: g = Graph(self.guess, self.belief, self.build_seconds, self.error, self.world); g.base = max(self.guess) + 3
        seen = [Flyer(g, l) for l in some]; known = g.both().sum(0); weight = np.array(weight) * np.array([known[g.floors() <= f.top].sum() for f in seen]); return g, seen, weight / weight.sum()
    def new_speed(self, times, best, rng):
        """The same for one more flyer from nothing, that is polished if that pays: PL per second, below `best`."""
        if not self.flyers and not self.guess: return 1e9
        g, seen, weight = self.first(rng); times = np.array(times, float); top = np.array([f.top for f in seen], float); gain = np.einsum('ftk,fk->ft', g.after(seen, [times] * len(seen)), np.maximum(0, best - (top[:, None] - np.arange(DEEP)))); now = np.maximum(0, best - top)
        low, high = 0.0, float(weight @ np.maximum(now, gain.max(1))) / self.build_seconds + 1e-15  # the price of a second at which all of it is just worth what it costs
        for _ in range(26):
            price = (low + high) / 2
            if float(weight @ np.maximum(now, (gain - price * times).max(1))) > price * self.build_seconds: low = price
            else: high = price
        return low
    def new_score(self, times, price, rng):
        """The score of one more flyer from nothing, that is polished if that pays, for a fixed price per second."""
        if not self.flyers and not self.guess: return -1e9
        g, seen, weight = self.first(rng); top = np.array([f.top for f in seen], float)
        times = np.array(times, float); p = g.after(seen, [times] * len(seen)); pl = top[:, None] - np.arange(DEEP); low, high = top.min() - DEEP, top.max() + 1 + price * self.build_seconds
        for _ in range(24):
            z = (low + high) / 2; go = np.einsum('ftk,fk->ft', p, np.maximum(0, z - pl)) - price * times
            if float(weight @ np.maximum(np.maximum(0, z - top), go.max(1))) < price * self.build_seconds: low = z
            else: high = z
        return high
def edge(p, cost):
    """Where E[max(0, z - result)] = cost, for results 0, -1, -2, .. with the chances p (last axis): z against the PL of now."""
    up = p[..., ::-1]; share = np.cumsum(up, -1); area = np.cumsum(share, -1)  # area[k]: the gain at one above result k, counted from the lowest one
    k = np.minimum((area < cost[..., None]).sum(-1), p.shape[-1] - 1); before = np.where(k > 0, np.take_along_axis(area, np.maximum(k - 1, 0)[..., None], -1)[..., 0], 0.0)
    return k - (p.shape[-1] - 1) + (cost - before) / np.maximum(1e-12, np.take_along_axis(share, k[..., None], -1)[..., 0])
class Flyer:
    """`said`: how well every rate, every faster or slower and every floor explain what polishing did to it."""
    def __init__(self, graph, loads):
        self.graph, self.first, self.first_top, self.said, self.worked = graph, loads, max(loads), np.ones((len(RATE), len(graph.belief.other), DEEP)), 0.0; self.now(loads)
    def now(self, loads):
        self.loads, self.top, self.n = loads, max(loads), counts(loads); own = self.said * self.graph.belief.how[None, :, None]; sums = own.sum(1); self.own = own / sums[:, None, :]; self.how_likely = np.log(sums + 1e-300)
    def saw(self, seconds, loads):
        """So long it was polished, and this came out."""
        p = floored(reach(self.n, np.float64(seconds), self.graph.belief.rate), self.top - self.graph.floors()); k = self.top - max(loads); self.said = self.said * (p[..., k] if 0 <= k < DEEP else 1e-6) + 1e-12; self.worked += seconds; self.now(loads); self.graph._both = None; self.graph.version += 1
def learn(rows, passes=1):
    """A `Belief` that fits these steps (see record.py): the best of some, by how likely they make all that was seen, one graph after the other."""
    by = collections.defaultdict(dict); [by[r['graph'], r['seed']].__setitem__(r['stage'], r) for r in rows if r['loads']]
    def fits(b):
        total = 0.0; groups = {}
        for (g, _), steps in by.items():
            if 0 not in steps: continue
            if g not in groups: groups[g] = Graph(None, b)
            f = groups[g].built(steps[0]['loads'], 5)
            for s in [s for s in sorted(steps) if s and s - 1 in steps]: f.saw(steps[s].get('given', OLD.get(s)), steps[s]['loads'])
        for G in groups.values():
            l = np.log(b.prior)[:, None] + np.log(b.floor)[None, :] + sum(f.how_likely + np.where(G.floors() > min(f.first_top, f.top), -1e3, 0.0)[None, :] for f in G.flyers); total += float(np.log(np.exp(l - l.max()).sum()) + l.max())
        return total
    best = (-1e18, None); rng = np.random.default_rng(0)
    trial = [dict(middle=m, wide=w) for m in (-4.5, -3, -1.5)  for w in (.8, 1.6)]
    for t in trial: b = Belief(**t); best = max(best, (fits(b), id(b), b), key=lambda x: x[0])
    b = best[-1]; keep = best[0]
    for _ in range(25):  # small random steps for the chances of being faster or slower
        how = np.maximum(.01, b.how * np.exp(rng.normal(0, .5, len(b.how)))); c = Belief.__new__(Belief); c.prior, c.other, c.how, c.rate, c.floor = b.prior, b.other, how / how.sum(), b.rate, b.floor
        if rng.random() < .4: c.floor = rng.uniform(.2, .85) ** np.arange(DEEP); c.floor /= c.floor.sum()
        f = fits(c)
        if f > keep: keep, b = f, c
    return b
OLD = {1: 4, 2: 12, 3: 36}  # seconds of the stages in recordings that do not say them
