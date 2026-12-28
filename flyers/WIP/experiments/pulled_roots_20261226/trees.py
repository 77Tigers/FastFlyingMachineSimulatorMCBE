"""Trees of pushes, for any speed: one or more roots that are only pulled, and everybody else pushed by its parent. trees.py EXE MOVES CYCLE MINUTES STEPS SEEDS BUILD LONG[,LONG..] [--rests 2] [--shapes]
Segments that move in a row cannot be pushed by all others that do (3.33 bps: two families, so two roots). A *bridge* is a segment with another word that one family can push and that pushes the other, so that one root is enough. Goes through: which word the bridge has, after how many segments it leaves the first chain, and how long the two
chains are (LONG, like 9+9: the first one with its root, and the second one without the bridge). Moves that nobody pushes are pulled by the nearest that can (places along the tree), with the fewest duties so far; one move of every segment is left to its own child, as in ladder.py. All are estimated, the lightest BUILD built. Logs to out/trees.jsonl."""
import argparse, collections, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
def table(exe, m, C, rests):
    """(words, who can push which moves of whom {(source, victim): ticks}, the same for pulls)."""
    said = json.loads(subprocess.run([exe, 'options', str(m), str(C), str(rests), 'even'], capture_output=True, text=True, check=True).stdout); by = dict(push=collections.defaultdict(set), pull=collections.defaultdict(set))
    for o in said['options']: by[o['kind']][o['x'], o['y']].add(o['t'])
    return [w.replace('m', '1').replace('.', '0') for w in said['words']], by['push'], by['pull']
def graph(T, nodes):
    """nodes: [(word, parent or None)], parents first. None if a move is left that nobody can make."""
    W, push, pull = T; depth, child, duties, arrows = [], collections.defaultdict(list), collections.Counter(), {}
    for i, (w, p) in enumerate(nodes): depth.append(0 if p is None else depth[p] + 1); child[p].append(i)
    def add(v, kind, s, n): arrows[v, kind, s] = arrows.get((v, kind, s), 0) + n; duties[s] += 1
    for v, (w, p) in enumerate(nodes):
        moves = {t for t, c in enumerate(W[w]) if c == '1'}; pushed = push[nodes[p][0], w] & moves if p is not None else set(); left = moves - pushed
        if not left and child[v]:
            own = [(s, t) for s in child[v] for t in sorted(pull[nodes[s][0], w])]
            if own: s, t = own[0]; pushed = pushed - {t}; add(v, 'pull', s, 1)
        for t in sorted(left):
            can = [s for s in range(len(nodes)) if s != v and depth[s] >= depth[v] and t in pull[nodes[s][0], w]]
            if not can: return None
            add(v, 'pull', min(can, key=lambda s: (depth[s] - depth[v] + .5 * duties[s] - .5 * (s in child[v]), s)), 1)
        if pushed: add(v, 'push', p, len(pushed))
    return [W[w] for w, _ in nodes], arrows
def bridged(T, m, C, longs):
    """{name: graph} with one root and one bridge."""
    W, push, _ = T; row = {s: W.index(''.join('1' if (t - s) % C in range(0, 2 * m, 2) else '0' for t in range(C))) for s in range(0, C, 2)}; found = {}; first, second = longs
    for at in range(min(4, first)):
        for b in range(len(W)):
            if b in row.values(): continue
            for s in range(0, C, 2):
                if len(push[row[-4 * at % C], b]) < m - 1 or len(push[b, row[s]]) < m - 1 or (s % 4 == 0 and C % 4 == 0): continue
                nodes = [(row[-4 * i % C], i - 1 if i else None) for i in range(first)] + [(b, at)] + [(row[(s - 4 * i) % C], first + i) for i in range(second)]; g = graph(T, nodes)
                if g: found[f'{first}+{second} bridge {W[b][::2]} after {at + 1}, then {s}'] = g
    return found
def shaped(T, m, C, shape):
    """A graph without a bridge from a shape: 3:4:4+9+9 is a chain that splits after its third segment into two of 4, and two whole chains. Every chain starts 2 ticks later than the one before, so they are of the two families in turns."""
    W = T[0]; row = lambda s: W.index(''.join('1' if (t - s) % C in range(0, 2 * m, 2) else '0' for t in range(C))); nodes = []
    for r, chain in enumerate(shape.split('+')):
        trunk, *arms = [int(x) for x in chain.split(':')]; first = len(nodes); nodes += [(row((2 * r - 4 * i) % C), first + i - 1 if i else None) for i in range(trunk)]
        for arm in arms: at = len(nodes); nodes += [(row((2 * r - 4 * (trunk + i)) % C), at + i - 1 if i else first + trunk - 1) for i in range(arm)]
    return graph(T, nodes)
def main():
    arg = argparse.ArgumentParser(); add = arg.add_argument; [add(n) for n in ('exe',)]; [add(n, type=int) for n in ('moves', 'cycle')]; add('minutes', type=float); [add(n, type=int) for n in ('steps', 'seeds', 'build')]; add('long'); add('--rests', type=int, default=2); add('--shapes', action='store_true', help='LONG are shapes such as 3:4:4+3:4:4 (two chains that split after the third segment) or 6+6+6+6, without a bridge'); o = arg.parse_args()
    exe = os.path.abspath(o.exe); end = time.time() + 60 * o.minutes; T = table(exe, o.moves, o.cycle, o.rests); graphs = {}
    for l in o.long.split(','):
        if o.shapes: g = shaped(T, o.moves, o.cycle, l); graphs.update({f'{len(g[0])} shape {l}': g} if g else {})
        else: graphs.update(bridged(T, o.moves, o.cycle, [int(x) for x in l.split('+')]))
    with ThreadPoolExecutor(5) as pool: said = dict(zip(graphs, pool.map(lambda n: screen.estimate(exe, graphs[n]), graphs)))
    good = sorted((n for n in said if said[n] < 900), key=said.get); print(f'{len(graphs)} graphs, {len(good)} possible, said', [round(said[n], 1) for n in good[:o.build]], flush=True); best = {}
    def one(job):
        seed, n = job
        if time.time() > end: return
        f = os.path.join(here, 'out', f"t{o.moves}_{o.cycle}_{n.replace(' ', '_').replace(',', '').replace(':', '-')}_{o.steps}_{seed}"); l = screen.build(exe, graphs[n], o.steps, seed, f); w = screen.worth(l) if l else 999
        with open(os.path.join(here, 'out', 'trees.jsonl'), 'a') as log: log.write(json.dumps(dict(name='tree ' + n, moves=o.moves, cycle=o.cycle, seed=seed, steps=o.steps, said=said[n], loads=l, worth=w, text=screen.text(graphs[n]), flyer=os.path.basename(f) + '.flyer')) + '\n')
        best.setdefault(n, []).append((w, seed, l))
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(s, n) for s in range(1, o.seeds + 1) for n in good[:o.build]]))
    for n, got in sorted(best.items(), key=lambda b: min(b[1])[0]): w, s, l = min(got); print(f'{n}: said {said[n]:.1f} worth {w:.2f} (of {len(got)}) seed {s}:', *l or ['nothing'], flush=True)
if __name__ == '__main__': main()
