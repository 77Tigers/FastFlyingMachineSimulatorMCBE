"""The chances and the score of NOTES.md. No push limit, no speed and no size is in here: only how many blocks are above a limit, and work in seconds.

Every block that is too heavy goes away with the chance 1 - exp(-rate x seconds). The rate has two parts: the one of the graph, and how much faster or slower this very flyer is (`STUCK`: some hardly move at all). Both are only known as chances on a grid, and every step that was made
changes them (`Graph.saw`)."""
import collections, json, os
import numpy as np
RATE = np.linspace(np.log(1e-4), np.log(1.0), 36)  # log of the rate per second, for a graph
class Belief:
    """What is believed of a graph before anything was built: made from all graphs that were seen (`learn`)."""
    def __init__(self, middle=-3.5, wide=1.2, other=(-6, -3, -1.5, -.7, 0, .7), how=(.15, .1, .15, .2, .25, .15)):
        self.prior = np.exp(-.5 * ((RATE - middle) / wide) ** 2); self.prior /= self.prior.sum(); self.other, self.how = np.array(other, float), np.array(how, float) / sum(how); self.rate = np.exp(RATE[:, None] + self.other[None, :])
BELIEF = Belief()
DEEP = 12  # so many push limits below the one of a flyer are looked at
def counts(loads):
    """The blocks above every limit from the PL of a flyer down."""
    l = np.array(loads); return np.maximum(0, l[None, :] - (l.max() - np.arange(DEEP))[:, None]).sum(1).astype(float)
def reach(n, seconds, rate):
    """The chance to end at the PL of now, 1 less, 2 less, .. after so many seconds. n: `counts`, seconds: any shape that goes with n[..., 0]; the rates come first in the result."""
    gone = np.log(-np.expm1(-rate.reshape(rate.shape + (1,) * np.ndim(seconds)) * seconds) + 1e-300); at_most = np.exp(gone[..., None] * n); at_most[..., 0] = 1.0
    out = at_most.copy(); out[..., :-1] -= at_most[..., 1:]; return out
class Graph:
    def __init__(self, guess, belief=BELIEF, build_seconds=5.0):
        """guess: loads by the estimate, or None."""
        self.belief, self.guess, self.flyers, self.build_seconds, self.version = belief, guess, [], build_seconds, 0; self._post = None
    def built(self, loads, seconds):
        n = len(self.flyers); self.build_seconds = (self.build_seconds * (n + 1) + seconds) / (n + 2); f = Flyer(self, loads); self.flyers.append(f); self.version += 1; return f
    def rates(self):
        """The chances of every rate of the graph, by all its flyers."""
        if self._post is None:
            l = np.log(self.belief.prior + 1e-300) + sum((f.how_likely for f in self.flyers), np.zeros(len(RATE))); p = np.exp(l - l.max()); self._post = p / p.sum()
        return self._post
    def scores(self, flyers, times, price):
        """The score of polishing for each of these flyers: the best of its times (one row per flyer). price: PL per second."""
        n = np.array([f.n for f in flyers])[:, None, :]; p = reach(np.broadcast_to(n, (len(flyers), len(times[0]), DEEP)), np.array(times, float), self.belief.rate)  # rate, other, flyer, time, limit
        p = np.einsum('i,fij,ijftk->ftk', self.rates(), np.array([f.own for f in flyers]), p); top = np.array([f.top for f in flyers]); return top + edge(p, price * np.array(times, float)).min(1)
    def new_score(self, times, price, rng, samples=16):
        """The score of one more flyer from nothing, that is polished if that pays. What comes out is taken from what came out before; with little of that also from the estimate, that may be wrong by some PL in both directions."""
        some = [f.first for f in self.flyers]
        if len(some) > samples: some = [some[i] for i in rng.choice(len(some), samples, replace=False)]
        weight = [1.0] * len(some)
        # The next one may well be lighter than all so far: 1 PL away from one that was seen about a tenth as often as just like it (spread.py: 50 graphs, 698 builds).
        away = .1 + .1 / max(1, len(some)); some, weight = [[x + d for x in l] for l in some for d in (-1, 0, 1)], [w * (1.0 if d == 0 else away) for w in weight for d in (-1, 0, 1)]
        if len(self.flyers) < 6 and self.guess:
            for shift in (-1, 0, 1, 2, 3, 5): some.append([max(1, round(x + shift)) for x in self.guess]); weight.append(2.0 / 6)
        if not some: return -1e9
        weight = np.array(weight) / sum(weight); times = np.array(times, float); n = np.array([counts(l) for l in some])[:, None, :]; top = np.array([max(l) for l in some], float)
        p = np.einsum('i,j,ijftk->ftk', self.rates(), self.belief.how, reach(np.broadcast_to(n, (len(some), len(times), DEEP)), np.broadcast_to(times, (len(some), len(times))), self.belief.rate)); pl = top[:, None] - np.arange(DEEP)
        low, high = top.min() - DEEP, top.max() + 1 + price * self.build_seconds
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
    def __init__(self, graph, loads):
        self.graph, self.first, self.said, self.worked = graph, loads, np.ones((len(RATE), len(graph.belief.other))), 0.0; self.now(loads)
    def now(self, loads):
        self.loads, self.top, self.n = loads, max(loads), counts(loads); b = self.graph.belief; own = self.said * b.how[None, :]; self.own = own / own.sum(1, keepdims=True); self.how_likely = np.log(self.said @ b.how + 1e-300)
    def saw(self, seconds, loads):
        """So long it was polished, and this came out."""
        p = reach(self.n, np.float64(seconds), self.graph.belief.rate); k = self.top - max(loads); self.said = self.said * (p[..., k] if 0 <= k < DEEP else 1e-6) + 1e-12; self.worked += seconds; self.now(loads); self.graph._post = None; self.graph.version += 1
def learn(rows, passes=1):
    """A `Belief` that fits these steps (see record.py): the best of some, by how likely they make all that was seen, one graph after the other."""
    by = collections.defaultdict(dict); [by[r['graph'], r['seed']].__setitem__(r['stage'], r) for r in rows if r['loads']]
    def fits(b):
        total = 0.0; groups = collections.defaultdict(list)
        for (g, _), steps in by.items():
            f = Flyer(Graph(None, b), steps[0]['loads']) if 0 in steps else None
            if f is None: continue
            for s in [s for s in sorted(steps) if s and s - 1 in steps]: f.saw(steps[s].get('given', OLD.get(s)), steps[s]['loads'])
            groups[g].append(f.how_likely)
        for L in groups.values(): total += (lambda t: float(np.log(b.prior @ np.exp(t - t.max()) + 1e-300) + t.max()))(sum(L))
        return total
    best = (-1e18, None); rng = np.random.default_rng(0)
    trial = [dict(middle=m, wide=w) for m in (-4.5, -3.5, -2.5) for w in (.8, 1.5)]
    for t in trial: b = Belief(**t); best = max(best, (fits(b), id(b), b), key=lambda x: x[0])
    b = best[-1]; keep = best[0]
    for _ in range(25):  # small random steps for the chances of being faster or slower
        how = np.maximum(.01, b.how * np.exp(rng.normal(0, .5, len(b.how)))); c = Belief.__new__(Belief); c.prior, c.other, c.how, c.rate = b.prior, b.other, how / how.sum(), b.rate; f = fits(c)
        if f > keep: keep, b = f, c
    return b
OLD = {1: 4, 2: 12, 3: 36}  # seconds of the stages in recordings that do not say them
