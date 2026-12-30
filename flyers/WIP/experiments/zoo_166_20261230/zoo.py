"""Graphs at 1.66 bps, as different as possible. Text as on the page: "A>B 1" A pushes B, "B<A 1" B pulls A. `python zoo.py` lists them.
With one move per cycle every segment has exactly one mover, so every part is one loop with trees on it; more moves (2 in 12 ticks, 3 in 18) allow the rest."""
import itertools


class G:
    def __init__(self): self.n, self.arrows = 0, []
    def new(self, k=1): self.n += k; return list(range(self.n - k, self.n))
    def push(self, a, b, m=1): self.arrows.append((b, 'push', a, m)); return b   # a pushes b
    def pull(self, a, b, m=1): self.arrows.append((b, 'pull', a, m)); return b   # a pulls b
    def pair(self, m=1): a, b = self.new(2); self.push(a, b, m); self.pull(b, a, m); return a, b
    def ring(self, k, kinds='>'):
        r = self.new(k)
        for i, kind in zip(range(k), itertools.cycle(kinds)): (self.push if kind == '>' else self.pull)(r[i], r[(i + 1) % k])
        return r
    def chain(self, at, k, kinds='>'):
        for _, kind in zip(range(k), itertools.cycle(kinds)): at = (self.push if kind == '>' else self.pull)(at, self.new()[0])
        return at
    def fan(self, at, k, kinds='>'): return [self.chain(at, 1, kind) for _, kind in zip(range(k), itertools.cycle(kinds))]
    def tree(self, at, ways, deep, kinds='>'):
        if deep:
            for one in self.fan(at, ways, kinds): self.tree(one, ways, deep - 1, kinds)


ZOO = {}
def zoo(make): g = G(); make(g); ZOO[make.__name__] = (g.n, g.arrows, getattr(make, 'moves', 1)); return make
def moves(m):
    def mark(make): make.moves = m; return make
    return mark

# ---- one part, small
@zoo
def pair(g): g.pair()
@zoo
def ring_3(g): g.ring(3)
@zoo
def ring_3_pulls(g): g.ring(3, '<')
@zoo
def ring_4_mixed(g): g.ring(4, '><')
@zoo
def ring_9(g): g.ring(9)
@zoo
def ring_12_mixed(g): g.ring(12, '>><')
# ---- long and thin
@zoo
def snake_20(g): g.chain(g.pair()[1], 18)
@zoo
def towed_12(g): g.chain(g.pair()[0], 10, '<')
@zoo
def zigzag_16(g): g.chain(g.pair()[1], 14, '><')
@zoo
def both_ends(g): a, b = g.pair(); g.chain(b, 7); g.chain(a, 7, '<')
# ---- forks
@zoo
def star_8(g): g.fan(g.pair()[1], 8)
@zoo
def star_16(g): g.fan(g.pair()[1], 16)
@zoo
def star_12_both(g): g.fan(g.pair()[1], 12, '><')
@zoo
def binary_tree(g): g.tree(g.pair()[1], 2, 3)
@zoo
def ternary_tree(g): g.tree(g.pair()[1], 3, 2, '>><')
@zoo
def centipede(g):
    at = g.pair()[1]
    for _ in range(7): at = g.chain(at, 1); g.fan(at, 2, '><')
@zoo
def sun(g):
    for one in g.ring(6): g.fan(one, 2)
@zoo
def octopus(g):
    head = g.pair()[1]
    for _ in range(8): g.chain(head, 3)
# ---- several parts
@zoo
def two_pairs(g): g.pair(); g.pair()
@zoo
def three_pairs(g): [g.pair() for _ in range(3)]
@zoo
def six_pairs(g): [g.pair() for _ in range(6)]
@zoo
def twelve_pairs(g): [g.pair() for _ in range(12)]
@zoo
def pair_and_ring(g): g.pair(); g.ring(3)
@zoo
def four_rings(g): [g.ring(3) for _ in range(4)]
@zoo
def family(g): g.pair(); g.ring(3); g.ring(4, '><'); g.ring(5); g.ring(6)
@zoo
def snakes(g): [g.chain(g.pair()[1], 6) for _ in range(3)]
@zoo
def two_stars(g): [g.fan(g.pair()[1], 6) for _ in range(2)]
@zoo
def star_and_snake(g): g.fan(g.pair()[1], 8); g.chain(g.pair()[1], 8)
@zoo
def push_team_pull_team(g): g.ring(4); g.ring(4, '<')
@zoo
def zoo_of_all(g): g.pair(); g.ring(5, '>><'); g.fan(g.pair()[1], 5); g.chain(g.pair()[0], 5, '<'); g.tree(g.pair()[1], 2, 2)
# ---- a heavy part with light ones beside it that can take its power over
@zoo
def ring_and_2_pairs(g): g.ring(3); [g.pair() for _ in range(2)]
@zoo
def ring_and_3_pairs(g): g.ring(3); [g.pair() for _ in range(3)]
@zoo
def ring_and_5_pairs(g): g.ring(3); [g.pair() for _ in range(5)]
@zoo
def star_8_and_2_pairs(g): g.fan(g.pair()[1], 8); [g.pair() for _ in range(2)]
@zoo
def star_8_and_4_pairs(g): g.fan(g.pair()[1], 8); [g.pair() for _ in range(4)]
# ---- two or three moves per cycle: a segment can have several movers
@zoo
@moves(2)
def pair_double(g): g.pair(2)
@zoo
@moves(2)
def two_bosses(g): a, b = g.pair(2); c = g.push(a, g.new()[0]); g.pull(b, c); d = g.push(b, g.new()[0]); g.push(c, d)
@zoo
@moves(2)
def wheel(g):   # everybody is pushed by the one behind and by the hub, that they pull
    hub = g.new()[0]; r = g.new(4)
    for i in range(4): g.push(r[i], r[(i + 1) % 4]); g.push(hub, r[i])
    g.pull(r[0], hub); g.pull(r[2], hub)
@zoo
@moves(2)
def two_ladders(g):
    for _ in range(2):
        r = g.new(6); g.pull(r[1], r[0]); g.pull(r[2], r[0])
        for i in range(1, 6):
            if i < 5: g.push(r[i - 1], r[i]); g.pull(r[i + 1], r[i])
            else: g.push(r[4], r[5], 2)
@zoo
@moves(3)
def three_friends(g):   # everybody is moved once by each of the two others, and once more
    a, b, c = g.new(3)
    for x, y in ((a, b), (b, c), (c, a)): g.push(x, y, 2); g.pull(y, x)
@zoo
@moves(3)
def triple_and_pairs(g): g.pair(3); a, b, c = g.new(3); [(g.push(x, y, 2), g.pull(y, x)) for x, y in ((a, b), (b, c), (c, a))]


def parts(n, arrows):
    top = list(range(n))
    def find(i):
        while top[i] != i: i = top[i]
        return i
    for v, _, s, _ in arrows: top[find(v)] = find(s)
    return len({find(i) for i in range(n)})


if __name__ == '__main__':
    for name, (n, arrows, m) in ZOO.items():
        got = [0] * n
        for v, _, _, k in arrows: got[v] += k
        assert set(got) == {m}, (name, got)
        print(f'{name:22} {n:3} segments, {parts(n, arrows)} parts, {m} moves')
