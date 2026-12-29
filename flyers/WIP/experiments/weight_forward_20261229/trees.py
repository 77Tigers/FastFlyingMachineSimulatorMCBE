"""All trees of pushes with a few splits: trees.py OUT SPEED COPIES/TICKS DEPTH SPLITS ODD BUILD STEPS. Every segment is pushed by its parent and pulled by a child for what the parent cannot do, the root is only pulled (`dress` of tools/graphs.py). Arms go on to DEPTH. ODD: so many segments may have a word that is not the usual one (4 or 3 moves in a row).
All are asked of the estimate, for at most ASK seconds, the BUILD of least burden are built, the best 8 of these again with 8 times the steps."""
import itertools, json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
def shapes(depth, splits):
    """Trees as lists of parents: arms that leave another arm somewhere and go to the same depth or stop one or two before."""
    def grow(parents, depths, left):
        yield tuple(parents)
        if not left: return
        for at in range(len(parents)):
            if depths[at] + 1 > depth - 1: continue
            for end in (depth, depth - 2):
                p, d = list(parents), list(depths); last = at
                while d[last] < end: p.append(last); d.append(d[last] + 1); last = len(p) - 1
                if len(p) > len(parents): yield from grow(p, d, left - 1)
    yield from grow([None] + list(range(depth)), list(range(depth + 1)), splits)
def dressed(S, parents, copies, ticks, odd, rng):
    """Some way to give words to this tree."""
    usual = {w: next((p for p in S.plain if len(S.by['push'][w, p]) == S.m), None) for w in S.plain}; root = S.plain[0]; words = [root]; strange = set(rng.sample(range(1, min(len(parents), 9)), odd)) if odd else set()
    for v, p in enumerate(parents[1:], 1):
        can = [w for w in range(len(S.words)) if S.by['push'][words[p], w]]
        if v in strange: words.append(rng.choice([w for w in can if w not in S.plain or len(S.by['push'][words[p], w]) < S.m] or can))
        else: best = max(len(S.by['push'][words[p], w]) for w in can if w in S.plain) if any(w in S.plain for w in can) else 0; good = [w for w in can if w in S.plain and len(S.by['push'][words[p], w]) == best]; words.append(rng.choice(good or can))
    # Who pulls: a child if it can, else (and for the root) anybody not far in front, each time another choice.
    push, pull = S.by['push'], S.by['pull']; deep = [0]; made = {}; [deep.append(deep[p] + 1) for p in parents[1:]]; kids = [[c for c in range(len(parents)) if parents[c] == v] for v in range(len(parents))]; own = lambda b, s: S.later(words[s], b * ticks); near = lambda v, s, k=4: deep[v] < deep[s] <= deep[v] + k
    for v, p in enumerate(parents):
        spare = [(t, c) for c in kids[v] for t in S.moves(words[v]) if t in pull[words[c], words[v]]]; one = rng.choice(spare) if spare else None
        for t in S.moves(words[v]):
            if p is not None and t in push[words[p], words[v]] and (one is None or t != one[0]): made[v, t] = ('push', (0, p)); continue
            if one and t == one[0]: made[v, t] = ('pull', (0, one[1])); continue
            can = [(b, s) for b in range(copies) for s in range(len(parents)) if (b, s) != (0, v) and near(v, s, 5) and t in pull[own(b, s), words[v]]]
            if not can: return None
            made[v, t] = ('pull', rng.choice(can))
    return (words, made), 0
if __name__ == '__main__':
    out, speed, (copies, ticks), depth, splits, odd, many, steps = sys.argv[1], sys.argv[2], map(int, sys.argv[3].split('/')), *map(int, sys.argv[4:9]); S = graphs.Space(forward.EXE, *map(int, speed.split('/'))); rng = random.Random(int(os.environ.get('SEED', 1))); trees = list(dict.fromkeys(shapes(depth, splits))); end = time.time() + float(os.environ.get('ASK', 60)); seen, todo = set(), []
    for _ in range(int(os.environ.get('AGAIN', 60))):
        rng.shuffle(trees)
        for t in trees:
            d = dressed(S, t, copies, ticks, odd, rng)
            if not d: continue
            g = S.unfold(copies, ticks, d[0]); T = graphs.text(S.graph(g))
            if T not in seen and graphs.whole(S.graph(g)): seen.add(T); todo.append(g)
            if time.time() > end - .7 * float(os.environ.get('ASK', 60)): break
    rng.shuffle(todo)
    def ask(g):
        if time.time() > end: return None
        e = graphs.estimate(forward.EXE, S.graph(g)); return e and e['burden']
    with ThreadPoolExecutor(13) as p: said = sorted((b, i) for i, b in enumerate(p.map(ask, todo)) if b)
    if not said: print(len(trees), 'trees, none works'); sys.exit()
    run = forward.Run(S, out, 0, steps); name = f'{speed.replace("/", "_")} {copies}x{ticks} depth {depth} splits {splits} odd {odd}'
    with ThreadPoolExecutor(13) as p: got = sorted((r for r in p.map(lambda x: run.build(todo[x[1]], f'tree {x[0]:.2f}', None, None, name), said[:many]) if r[0]), key=lambda r: r[0])
    print(f'{name}: {len(trees)} trees, {len(todo)} graphs, asked {len(said)}, least burden {said[0][0]:.2f}; built {len(got)}: ' + ' '.join(f'{r[0]:.2f}' for r in got[:10]), flush=True)
    run.size = 8 * steps
    with ThreadPoolExecutor(8) as p: best = sorted((r for r in p.map(lambda r: run.build(r[2], 'tree again', None, r[0], name, 2), got[:8]) if r[0]), key=lambda r: r[0])
    print('   8 x the steps:', ' '.join(f'{r[0]:.2f}' for r in best), best[0][1], best[0][3], flush=True)
