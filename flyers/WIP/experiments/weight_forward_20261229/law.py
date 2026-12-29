"""(Does nothing now: it needs a hook `weigh` in the changes of tools/graphs.py, taken out again because it did not help, see NOTES 4.) graphs.Space with changes that go forward and to partners more often: `child` with other weights. WEIGHTS=partner,behind (times as often)."""
import os, random, sys
import forward, graphs
from graphs import some
P, Q = map(float, os.environ.get('WEIGHTS', '3,0.3').split(','))
class Law(graphs.Space):
    def child(self, inner, rng, loads):
        self.at = None; return super().child(inner, rng, loads)
    def near(self, made, copies, v, steps):
        return super().near(made, copies, v, steps)
    def weigh(self, words, made, copies, v, near, load):
        if len(words) != getattr(self, 'size', 0) or self.at is None: self.at, self.size = forward.places((words, made), copies), len(words)
        one = super().near(made, copies, v, 1); old = [s for (x, _), (_, (_, s)) in made.items() if x == v]; mine = sum(self.at[s] for s in old) / len(old)
        return [(1.5 ** (min(load) - load[x]) if load else 1) * (P if (b, x) in one else 1) * (Q if self.at[x] < mine - 1 else 1) for b, x in near]
