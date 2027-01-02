"""All backs of one symmetric kind: crowns.py OUT COPIES/TICKS LENGTH BUILD STEPS [FREE 1]. Every copy is a corner with a pure chain behind which every segment is pushed 3 times by the one behind it and pulled once by the next. The first FREE segments of a copy (the corner, and the next ones) can be moved by anybody that the timing allows within reach: all ways are asked of the estimate, the BUILD of least burden are built."""
import itertools, json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
def kind(S, copies, ticks, length, free):
    """Per free move all (how, (copy, segment))."""
    start = lambda t: ''.join('1' if (x - t) % S.cycle in range(0, 2 * S.m, 2) else '0' for x in range(S.cycle)); first = [(-4 * i) % S.cycle for i in range(length)]; words = [S.number[start(t)] for t in first]; made, ways = {}, []
    for v in range(length):
        for k in range(S.m):
            t = (first[v] + 2 * k) % S.cycle
            if v >= free: made[v, t] = ('pull', (0, v + 1)) if k == S.m - 1 and v + 1 < length else ('push', (0, v - 1)); continue
            can = [(how, (b, s)) for how in ('push', 'pull') for b in range(copies) for s in range(length) if (b, s) != (0, v) and (s <= v + 1 if how == 'push' else v < s <= v + 4) and (how == 'pull' or s <= v) and t in S.by[how][S.later(words[s], b * ticks), words[v]]]
            ways.append(((v, t), can))
    return words, made, ways
if __name__ == '__main__':
    out, (copies, ticks), length, many, steps = sys.argv[1], map(int, sys.argv[2].split('/')), *map(int, sys.argv[3:6]); free = int(sys.argv[6]) if len(sys.argv) > 6 else 1; S = graphs.Space(forward.EXE, 4, 12); words, made, ways = kind(S, copies, ticks, length, free); count = 1
    for _, c in ways: count *= len(c)
    rng = random.Random(1); MOST = float(os.environ.get('ASK', 60)); everything = itertools.product(*[c for _, c in ways]) if count < 200000 else (tuple(rng.choice(c) for _, c in ways) for _ in range(200000)); end = time.time() + MOST; seen, todo = set(), []
    for combo in everything:
        g = S.unfold(copies, ticks, (words, {**made, **{k: w for (k, _), w in zip(ways, combo)}})); G = S.graph(g); T = graphs.text(G)
        if T in seen or not graphs.whole(G): continue
        seen.add(T); todo.append(g)
        if len(todo) > 40000: break
    rng.shuffle(todo)
    def ask(g):
        if time.time() > end: return None
        e = graphs.estimate(forward.EXE, S.graph(g)); return e and e['burden']
    with ThreadPoolExecutor(13) as p: said = [(b, i) for i, b in enumerate(p.map(ask, todo)) if b]
    if not said: print(count, 'ways, nothing that can be built'); sys.exit()
    said.sort(); run = forward.Run(S, out, 0, steps); name = f'{copies}x{ticks} length {length} free {free}'
    with ThreadPoolExecutor(13) as p: got = [r for r in p.map(lambda x: run.build(todo[x[1]], f'crown {x[0]:.2f}', None, None, name), said[:many]) if r[0]]
    got.sort(key=lambda r: r[0]); print(f'{name}: {count} ways, {len(todo)} different, asked {len(said)}; least burden {said[0][0]:.2f}; built {len(got)}: ' + ' '.join(f'{r[0]:.2f}' for r in got[:10]), flush=True)
    if got:
        n = length; r = got[0]
        for (v, t), (how, (b, s)) in sorted(S.first(copies, r[2])[1].items()):
            if v < free: print(f'     move {t} of {v}: {how} by {s}+{b}')
        print('    ', r[1], r[3])
