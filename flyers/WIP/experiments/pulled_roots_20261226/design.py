"""Designs graphs in which segments have as few partners as possible, for any speed: design.py EXE MOVES CYCLE OUT MINUTES STEPS SEEDS BUILD [--sizes 8-16] [--rests 2] [--far 4] [--tails 0-2] [--seed 1]
A segment weighs about one block more for every partner beyond the second (NOTES.md, 05:20), however many moves they make for each other. A tree of pushes from one root that is only pulled has n - 1 pairs; every pull by somebody who is no parent or child yet adds one. So the ends of the tree should do these pulls: they have only one partner.
Makes random trees for half of the MINUTES (at most 5), gives the missing moves to whoever costs least, and builds the BUILD best ones, with real builds in turns. cost: partners beyond the second, and .3 for every step beyond the second between the depths of two that pull. OUT/log.jsonl; all designs, also those that were not built, go to OUT/designs.jsonl (for cup.py)."""
import argparse, collections, json, os, random, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen, trees
from breed import Space
def tree(space, rng, n, splits):
    """[(word, parent)]: a random tree of pushes, only a few segments push more than one."""
    W, push = space.W, space.by['push']; row = [w for w in range(len(W)) if any(all(W[w][(s + 2 * k) % space.C] == '1' for k in range(W[w].count('1'))) for s in range(space.C))]; m = W[0].count('1')
    nodes, kids = [(rng.choice(row) if rng.random() < .8 else rng.randrange(len(W)), None)], [0]; left = splits
    for _ in range(20 * n):
        if len(nodes) == n: return nodes
        ends = [i for i, k in enumerate(kids) if k == 0]; p = rng.choice(ends) if ends and (not left or rng.random() < .75) else rng.randrange(len(nodes))
        if kids[p] >= 2 or kids[p] == 1 and not left: continue
        can = [w for w in range(len(W)) if len(push[nodes[p][0], w]) >= m - 1]
        if not can: return None
        whole = [w for w in can if len(push[nodes[p][0], w]) == m]; w = rng.choice(whole) if whole and rng.random() < .7 else rng.choice(can)
        left -= kids[p] == 1; kids[p] += 1; nodes.append((w, p)); kids.append(0)
def dress(space, nodes, far):
    """Gives every move to somebody: (graph, cost) or None."""
    push, pull = space.by['push'], space.by['pull']; n = len(nodes); depth = []; kids = collections.defaultdict(list); friends = [set() for _ in nodes]; made = {}; todo = []
    for i, (w, p) in enumerate(nodes):
        depth.append(0 if p is None else depth[p] + 1); kids[p].append(i)
        if p is not None: friends[i].add(p); friends[p].add(i)
    for v, (w, p) in enumerate(nodes):
        ms = space.moves(w); can = push[nodes[p][0], w] if p is not None else set(); back = [(t, s) for s in kids[v] for t in ms if t in pull[nodes[s][0], w]]
        for t in ms:
            if t in can: made[v, t] = ('push', p)
        lost = [t for t in ms if t not in can]; own = dict(back)
        for t in lost:
            if t in own: made[v, t] = ('pull', own[t])
            else: todo.append((v, t))
        if not lost and back: t, s = back[0]; made[v, t] = ('pull', s)
    far_cost = 0; price = lambda s: max(0, len(friends[s]) - 1)  # what one partner more costs: nothing for an end
    for v, t in todo:
        w = nodes[v][0]; can = [s for s in range(n) if s != v and depth[v] <= depth[s] <= depth[v] + far + 2 and t in pull[nodes[s][0], w]]
        if not can: return None
        cost = lambda s: 0 if s in friends[v] else min(1, price(s)) + .5 * max(0, len(friends[s]) - 2) + .3 * max(0, depth[s] - depth[v] - 2)
        s = min(can, key=lambda s: (cost(s), depth[s])); made[v, t] = ('pull', s); far_cost += .3 * max(0, depth[s] - depth[v] - 2); friends[v].add(s); friends[s].add(v)
    return ([w for w, _ in nodes], made), sum(max(0, len(f) - 2) for f in friends) + .5 * sum(max(0, len(f) - 3) for f in friends[1:]) + far_cost, sum(len(f) == 1 for f in friends)
def look(job):
    """The best graphs of one random run."""
    exe, m, C, rests, seed, seconds, sizes, far, tails = job; space = Space(exe, m, C, rests); rng = random.Random(seed); end = time.time() + seconds; found = {}
    while time.time() < end:
        nodes = tree(space, rng, rng.randint(*sizes), rng.randint(0, 4)); got = dress(space, nodes, far) if nodes else None
        if not got or not tails[0] <= got[2] <= tails[1]: continue
        words, arrows = space.arrows(got[0]); key = json.dumps([sorted(collections.Counter(tuple(sorted((k, words[x].find('1'), n) for (v, k, x), n in arrows.items() if v == s)) for s in range(len(words))).items(), key=str)], default=str)
        if key not in found or got[1] < found[key][0]: found[key] = (got[1], len(words), screen.text((words, arrows)))
        if len(found) > 4000: found = dict(sorted(found.items(), key=lambda f: f[1][0])[:1000])
    return sorted(found.values())[:400]
def main():
    arg = argparse.ArgumentParser(); add = arg.add_argument; add('exe'); add('moves', type=int); add('cycle', type=int); add('out'); add('minutes', type=float); [add(n, type=int) for n in ('steps', 'seeds', 'build')]; pair = lambda t: tuple(int(x) for x in t.split('-')); add('--sizes', type=pair, default=(8, 16)); add('--rests', type=int, default=2); add('--far', type=int, default=4); add('--tails', type=pair, default=(0, 2)); add('--jobs', type=int, default=6); add('--seed', type=int, default=1); o = arg.parse_args()
    exe = os.path.abspath(o.exe); os.makedirs(o.out + '/flyers', exist_ok=True); end = time.time() + 60 * o.minutes; found = {}
    with ProcessPoolExecutor(4) as pool:
        for part in pool.map(look, [(exe, o.moves, o.cycle, o.rests, s, min(300, 30 * o.minutes), o.sizes, o.far, o.tails) for s in range(4 * o.seed - 3, 4 * o.seed + 1)]): found.update({t: (c, n) for c, n, t in part})
    order = sorted(found, key=lambda t: found[t]); open(os.path.join(o.out, 'designs.jsonl'), 'w').writelines(json.dumps(dict(cost=found[t][0], loads=None, text=t)) + '\n' for t in order); print(len(order), 'graphs; cost', collections.Counter(round(c, 1) for c, _ in found.values()).most_common(8), 'best', [found[t] for t in order[:5]], flush=True)
    by = collections.defaultdict(list); [by[found[t]].append(t) for t in order]; todo = []  # not only one size
    while len(todo) < o.build and any(by.values()): todo += [by[k].pop(0) for k in sorted(k for k in by if by[k])[:12]]
    best = [99]; got = []
    def one(job):
        seed, t = job
        if time.time() > end: return
        p = [l.split() for l in t.splitlines()]; g = [l[1] for l in p if l[0] == 'word'], {(int(l[1]), l[2], int(l[3])): int(l[4]) for l in p if l[0] == 'arrow'}; f = os.path.join(o.out, 'flyers', f'{int(time.time() * 100)}_{todo.index(t)}_{seed}'); l = screen.build(exe, g, o.steps, seed, f); w = screen.worth(l) if l else 99
        open(os.path.join(o.out, 'log.jsonl'), 'a').write(json.dumps(dict(name='designed', moves=o.moves, cycle=o.cycle, seed=seed, steps=o.steps, cost=found[t][0], loads=l, worth=w, text=t, flyer=os.path.basename(f) + '.flyer')) + '\n'); got.append((w, found[t], l))
        if w < best[0]: best[0] = w; print(f'{w:.2f} cost {found[t][0]:.1f}', *sorted(l, reverse=True), flush=True)
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(one, [(s, t) for s in range(1, o.seeds + 1) for t in todo[:o.build]]))
    for w, c, l in sorted(got)[:12]: print(f'{w:.2f}', c, *(sorted(l, reverse=True) if l else ['nothing']))
    print(len(got), 'builds,', sum(not l for *_, l in got), 'came to nothing')
if __name__ == '__main__': main()
