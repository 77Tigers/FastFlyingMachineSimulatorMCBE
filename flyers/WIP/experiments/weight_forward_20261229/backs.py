"""Backs of all shapes at 3.33 bps, drawn by hand and not chosen by their PL. (what it is, copies, ticks between copies, segments); a segment is `start` and who pushes it: s, or s+k for segment s of the k-th copy further on; s*2,r*2 shares out the moves. A pusher always starts 4 ticks after its victim.
Without a pusher it is only pulled: by the segments nearest in front that start 2, 4, 6 and 8 ticks after it. `<s+k` after it: its first moves are pulled by these. Turned copies make them symmetric."""
import collections
ALL = {
    'triangle': ('the smallest ring of pushes', 3, 4, ['0 0+1']),
    'hexagon': ('a ring of 6', 6, 4, ['0 0+1']),
    'nonagon': ('a ring of 9', 9, 4, ['0 0+1']),
    'eight': ('two triangles that share a corner', 1, 0, ['0 2*2,4*2', '8 0', '4 1', '8 0', '4 3']),
    'clover': ('three triangles that share a corner', 1, 0, ['0 2*2,4*1,6*1', '8 0', '4 1', '8 0', '4 3', '8 0', '4 5']),
    'flower': ('a triangle with a triangle on every corner', 3, 4, ['0 0+1*2,2*2', '8 0', '4 1']),
    'star of David': ('two triangles 6 ticks apart that pull each other', 2, 6, ['0 2 <1+1', '8 0 <2+1', '4 1 <0+1']),
    'crown': ('two rings of 6 that pull each other', 2, 6, ['0 5 <1+1', '8 0 <2+1', '4 1 <3+1', '0 2 <4+1', '8 3 <5+1', '4 4 <0+1']),
    'twins': ('two roots that are only pulled, each with a chain of 5', 2, 6, ['0', '8 0', '4 1', '0 2', '8 3', '4 4']),
    'butterfly': ('two roots with two wings each', 2, 6, ['0', '8 0', '4 1', '0 2', '8 0', '4 4', '0 5']),
    'pinwheel': ('six roots, 2 ticks apart, each with a short arm', 6, 2, ['0', '8 0']),
    'big pinwheel': ('six roots, 2 ticks apart, each with an arm of 3', 6, 2, ['0', '8 0', '4 1', '0 2']),
    'tree': ('two roots, the arm of each splits in two and again', 2, 6, ['0', '8 0', '4 1', '4 1', '0 2', '0 2', '0 3', '0 3']),
    'hourglass': ('a triangle and a hexagon that share a corner', 1, 0, ['0 2*2,7*2', '8 0', '4 1', '8 0', '4 3', '0 4', '8 5', '4 6']),
    'three twins': ('three pairs of roots around, 4 ticks apart', 3, 4, ['0', '8 0', '4 1', '2', '10 3', '6 4']),
}
THREE = {  # the same at 3 bps, where five pushes go around
    'pentagon': ('the smallest ring of pushes', 5, 4, ['0 0+1']),
    'ring of 10': ('a ring of 10', 10, 4, ['0 0+1']),
    'two pentagons': ('two rings of 5 that share a corner', 1, 0, ['0 4*2,8*1', '6 0', '2 1', '8 2', '4 3', '6 0', '2 5', '8 6', '4 7']),
    'snake': ('a root that its own chain pulls', 1, 0, ['0', '6 0', '2 1', '8 2', '4 3', '0 4', '6 5']),
    'two snakes': ('a root with two chains', 1, 0, ['0', '6 0', '2 1', '8 2', '4 3', '6 0', '2 5', '8 6', '4 7']),
}
def make(S, which):
    """The inner graph."""
    _, copies, ticks, units = {**ALL, **THREE}[which]; n = len(units); start = lambda t: ''.join('1' if (x - t) % S.cycle in range(0, 2 * S.m, 2) else '0' for x in range(S.cycle)); words = [S.number[start(int(u.split()[0]))] for u in units]
    who = lambda t: (int(t.split('+')[1]) if '+' in t else 0, int(t.split('+')[0])); word = lambda b, s: S.later(words[s], b * ticks); made = {}
    depth = {}; push = {}
    for v, u in enumerate(units):
        for part in u.split()[1:]:
            if part[0] == '<': continue
            push[v] = [who(p.split('*')[0]) for p in part.split(',') for _ in range(int(p.split('*')[1]) if '*' in p else 1)]
        depth[v] = 1 + depth[push[v][0][1]] if v in push and push[v][0][1] in depth else 0
    friends = collections.defaultdict(set); [friends[x].add(y) for v, p in push.items() for b, s in p for x, y in ((v, s), (s, v))]
    for v, u in enumerate(units):
        ticks_ = sorted(S.moves(words[v]), key=lambda t: (t - int(u.split()[0])) % S.cycle); pulls = [who(p[1:]) for p in u.split()[1:] if p[0] == '<']; first = push.get(v); slots = (first * S.m)[:S.m] if first and len(first) == 1 else first
        for i, t in enumerate(ticks_):
            pull = next((p for p in pulls if t in S.by['pull'][word(*p), words[v]]), None)
            if pull: made[v, t] = ('pull', pull); continue
            if slots:
                p = slots[i]; assert t in S.by['push'][word(*p), words[v]], (which, v, t, p); made[v, t] = ('push', p); continue
            can = [(len(friends[s]) + abs(depth[s] - depth[v] - 1.5), s, b) for b in range(copies) for s in range(n) if (b, s) != (0, v) and t in S.by['pull'][word(b, s), words[v]] and depth[s] > depth[v]]
            assert can, (which, v, t, 'nobody can pull'); _, s, b = min(can); made[v, t] = ('pull', (b, s)); friends[v].add(s); friends[s].add(v)
    return S.unfold(copies, ticks, (words, made))
