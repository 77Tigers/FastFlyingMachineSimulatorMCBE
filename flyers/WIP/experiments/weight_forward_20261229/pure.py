"""The two shapes that everything ends at, pure, with longer chains: pure.py OUT SPEED LENGTHS STEPS SEEDS [KIND]. snake (3/10): a root pulled by its own chain, every other segment pushed by the one behind and pulled once by the next. triangle (4/12): the first three push each other. roots (4/12): two such chains 6 ticks apart, each root pulled by both."""
import os, sys, json, statistics as st
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
def pure(S, kind, length):
    m, c = S.m, S.cycle; word = lambda t: S.number[''.join('1' if (x - t) % c in range(0, 2 * m, 2) else '0' for x in range(c))]; base = {'snake': 1, 'triangle': 1, 'roots': 2}[kind]; words, made = [], {}
    start = [(b * 6 - 4 * i) % c for b in range(base) for i in range(length)]; words = [word(t) for t in start]
    for b in range(base):
        for i in range(length):
            v = b * length + i; ticks = [(start[v] + 2 * k) % c for k in range(m)]
            for t in ticks:
                nxt = v + 1 if i + 1 < length and t in S.by['pull'][words[v + 1], words[v]] else None
                if i or kind == 'triangle':
                    p = v - 1 if i else 2
                    made[v, t] = ('pull', nxt) if nxt is not None else ('push', p)
                else: made[v, t] = ('pull', min((j for j in range(base * length) if j % length and t in S.by['pull'][words[j], words[v]]), key=lambda j: j % length))
    return words, made
if __name__ == '__main__':
    out, speed, lengths, steps, seeds = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(',')], int(sys.argv[4]), int(sys.argv[5]); kind = sys.argv[6] if len(sys.argv) > 6 else 'snake'; S = graphs.Space(forward.EXE, *map(int, speed.split('/'))); os.makedirs(out + '.d', exist_ok=True)
    def one(j):
        n, s = j; g = S.graph(pure(S, kind, n)); path = f'{out}.d/{kind}_{speed.replace("/", "_")}_{n}_{s}_{steps}'; l = graphs.build(forward.EXE, g, steps, s, path, 8); return g, l, path
    with ThreadPoolExecutor(2) as p, open(out + '.jsonl', 'a') as f:
        jobs = [(n, s) for n in lengths for s in range(1, seeds + 1)]; got = {}
        for j, (g, l, path) in zip(jobs, p.map(one, jobs)): f.write(json.dumps(dict(words=g[0], a=[[v, k, s, c] for (v, k, s), c in sorted(g[1].items())], loads=l, steps=steps * len(g[0]) // 10, how=f'pure {kind}')) + '\n'); f.flush(); got.setdefault(j[0], []).append((next_step.level(l) if l else 99, l))
    for n, v in got.items(): v.sort(key=lambda x: x[0]); print(f'{kind} {speed} length {n:2}:', ' '.join(f'{y:.2f}' for y, _ in v), v[0][1], flush=True)
