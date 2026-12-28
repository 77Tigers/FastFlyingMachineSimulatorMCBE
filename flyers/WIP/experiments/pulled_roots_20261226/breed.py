"""Changes graphs a little at a time and judges them by real builds, not by the estimate, for any speed: breed.py EXE OUT MINUTES STEPS JOBS START.. [--rests 2] [--seed 1]
START: a flyer or a timing file (.t), or a log (.jsonl): its five graphs with the lightest flyers. A graph says for every move who makes it, by push or pull. A child has one to three moves made by somebody else, or an end segment more or less. Of four children the one that the estimate likes best is built. A short build is luck by a few tenths, so the score of
a graph is what its builds are worth, halfway to what its parent is worth as long as there is one build only, and the best graphs are built again now and then. Half of the changes take work from the segments that were the heaviest in its lightest flyer, and light ones get it more often. OUT/log.jsonl keeps all and goes on from there."""
import argparse, collections, json, os, random, sys, threading, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen, trees
class Space:
    """What can move whom. A graph here: (words by number, {(victim, tick): (kind, source)})."""
    def __init__(self, exe, m, C, rests): self.W, push, pull = trees.table(exe, m, C, rests); self.by = dict(push=push, pull=pull); self.C = C
    def moves(self, w): return [t for t, c in enumerate(self.W[w]) if c == '1']
    def arrows(self, g):
        a = collections.Counter((v, k, s) for (v, _), (k, s) in g[1].items()); return [self.W[w] for w in g[0]], dict(a)
    def of(self, words, arrows):
        """Gives every arrow its moves, or None: arrows only say how many."""
        nums = [self.W.index(w) for w in words]; made = {}
        for v, w in enumerate(nums):
            ms, slots = self.moves(w), [(k, s) for (x, k, s), n in arrows.items() if x == v for _ in range(n)]; got = {}
            def place(i, seen):
                for t in ms:
                    if t in seen or t not in self.by[slots[i][0]][nums[slots[i][1]], w]: continue
                    seen.add(t)
                    if t not in got or place(got[t], seen): got[t] = i; return True
                return False
            if len(slots) != len(ms) or not all(place(i, set()) for i in range(len(slots))): return None
            made.update({(v, t): slots[i] for t, i in got.items()})
        return nums, made
    def near(self, g, v, steps):
        links = collections.defaultdict(set)
        for (x, _), (_, s) in g[1].items(): links[x].add(s); links[s].add(x)
        found = {v}
        for _ in range(steps): found |= {b for a in found for b in links[a]}
        return found - {v}
    def child(self, g, rng, loads):
        """loads: of its lightest flyer, or []. Half of the changes are about a move that one of the heaviest makes or that moves it, and light segments get work more often."""
        words, made = list(g[0]), dict(g[1]); kind = rng.random(); heavy = [i for i, l in enumerate(loads) if l == max(loads)]
        if kind < .1 and len(words) > 3:  # an end that moves nobody, or that somebody else can stand in for, goes
            ends = [v for v in range(len(words)) if not any(s == v for _, s in made.values())]
            if not ends: return None
            v = rng.choice(ends); new = lambda x: x - (x > v); return [w for i, w in enumerate(words) if i != v], {(new(x), t): (k, new(s)) for (x, t), (k, s) in made.items() if x != v}
        if kind < .2:  # a new end, pushed as often as possible by one
            p = rng.randrange(len(words)); can = [w for w in range(len(self.W)) if set(self.moves(w)) == self.by['push'][words[p], w]]
            if not can: return None
            v = len(words); words.append(rng.choice(can)); made.update({(v, t): ('push', p) for t in self.moves(words[v])}); g = words, made
            if rng.random() < .5: return g
            loads, heavy = [], []
        for _ in range(rng.choice((1, 1, 2, 3))):
            h = rng.choice(heavy) if heavy and rng.random() < .5 else None; v = rng.choice(sorted({x for (x, _), (_, s) in made.items() if h in (x, s)})) if h is not None else rng.randrange(len(words))
            near = self.near((words, made), v, rng.choice((1, 2, 2, 3))) - ({h} if h != v else set()); near = sorted(near) or [v]; s = rng.choices(near, [1.5 ** (min(loads) - loads[x]) for x in near] if loads else None)[0]; k = rng.choice(('push', 'pull', 'pull')); can = sorted(self.by[k][words[s], words[v]]) if s != v else []
            if h not in (None, v): can = [t for t in can if made[v, t][1] == h]
            if not can: return None
            if k == 'push' and rng.random() < .5: made.update({(v, t): (k, s) for t in can})
            else: made[v, rng.choice(can)] = (k, s)
        return words, made
def main():
    arg = argparse.ArgumentParser(); add = arg.add_argument; add('exe'); add('out'); add('minutes', type=float); add('steps', type=int); add('jobs', type=int); add('start', nargs='+'); add('--rests', type=int, default=2); add('--seed', type=int, default=1); o = arg.parse_args()
    exe = os.path.abspath(o.exe); os.makedirs(o.out + '/flyers', exist_ok=True); log = os.path.join(o.out, 'log.jsonl'); end = time.time() + 60 * o.minutes; rng = random.Random(o.seed + len(screen.rows_of(log))); lock = threading.Lock(); pool = {}; space = None
    def parse(text): p = [l.split() for l in text.splitlines()]; return [l[1] for l in p if l[0] == 'word'], {(int(l[1]), l[2], int(l[3])): int(l[4]) for l in p if l[0] == 'arrow'}
    key = lambda g: json.dumps([g[0], sorted([list(a), b] for a, b in space.arrows(g)[1].items())])
    def put(g, parent, worths, loads=None):
        k = key(g); pool.setdefault(k, dict(g=g, parent=parent, worths=[], loads=[]))['worths'] += worths
        if loads and worths[0] <= min(pool[k]['worths']): pool[k]['loads'] = loads
    starts = []
    for s in o.start:
        if s.endswith('.jsonl'): starts += [(s, parse(t)) for t in list(dict.fromkeys(r['text'] for r in sorted((r for r in screen.rows_of(s) if r['loads']), key=lambda r: screen.worth(r['loads']))))[:5]]
        else: starts.append((s, parse(open(s).read()) if s.endswith('.t') else screen.read(exe, s)))
    for s, (words, arrows) in starts:
        if not space: space = Space(exe, words[0].count('1'), len(words[0]), o.rests)
        g = space.of(words, arrows); assert g, f'{s}: a piston that the tables do not have'; put(g, None, [])
    for r in screen.rows_of(log): g = space.of(*parse(r['text'])); put(g, None, [screen.worth(r['loads']) if r['loads'] else 99], r['loads'])
    def score(e):
        w = [min(x, 2 * min(e['worths'])) for x in e['worths']]; first = [e['parent']] if e['parent'] is not None and len(w) < 3 else []; return sum(first + w) / len(first + w)
    def pick():
        """(graph, what its parent is worth, seed)."""
        with lock:
            fresh = [e for e in pool.values() if not e['worths'] and not e.get('busy')]
            if fresh: e = fresh[0]; e['busy'] = 1; return e['g'], e['parent'], 1
            best = sorted((e for e in pool.values() if e['worths']), key=score)[:12]; e = best[min(int(rng.expovariate(.35)), len(best) - 1)] if best else rng.choice(list(pool.values()))
            if not e['worths']: return e['g'], e['parent'], rng.randrange(2, 10**6)  # the first builds are still busy
            if len(e['worths']) < 6 and rng.random() < .35 / max(1, len(e['worths']) - 1): return e['g'], e['parent'], len(e['worths']) + 1 + 100 * rng.randrange(50)
            up = score(e); kids = []
            for _ in range(200):
                c = space.child(e['g'], rng, e['loads'])
                if c and key(c) not in pool and screen.whole(space.arrows(c)) and c[1] != e['g'][1]: kids.append(c)
                if len(kids) == 4: break
        said = [(screen.estimate(exe, space.arrows(c)), i) for i, c in enumerate(kids)]
        return (kids[min(said)[1]], up, 1) if said and min(said)[0] < 900 else (e['g'], e['parent'], rng.randrange(10**6))
    def work(n):
        while time.time() < end:
            g, parent, seed = pick(); f = os.path.join(o.out, 'flyers', f'{n}_{int(time.time() * 100)}'); a = space.arrows(g); l = screen.build(exe, a, o.steps, seed, f); w = screen.worth(l) if l else 99
            with lock:
                if not l or w > min((x for e in pool.values() for x in e['worths']), default=99) + .25: os.path.exists(f + '.flyer') and os.remove(f + '.flyer'); kept = None
                else: kept = os.path.basename(f) + '.flyer'
                put(g, parent, [w], l); open(log, 'a').write(json.dumps(dict(name='bred', moves=a[0][0].count('1'), cycle=len(a[0][0]), seed=seed, steps=o.steps, loads=l, worth=w, parent=parent, flyer=kept, text=screen.text(a))) + '\n')
    threads = [threading.Thread(target=work, args=(n,)) for n in range(o.jobs)]; [t.start() for t in threads]; [t.join() for t in threads]
    print(sum(len(e['worths']) for e in pool.values()), 'builds,', len(pool), 'graphs')
    for e in sorted((e for e in pool.values() if e['worths']), key=score)[:8]: print(f'{score(e):.2f}', len(e['g'][0]), 'segments', [round(w, 2) for w in sorted(e['worths'])])
    r = min(screen.rows_of(log), key=lambda r: r['worth']); print('lightest', round(r['worth'], 2), r['loads'], r['flyer'])
if __name__ == '__main__': main()
