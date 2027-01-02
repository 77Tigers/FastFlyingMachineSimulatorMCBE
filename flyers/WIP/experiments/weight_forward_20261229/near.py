"""All graphs one or two changes away from START: near.py OUT.cand SPEED SECONDS EACH START.. The EACH lightest by `burden` per start and per number of changes, as lines for deep.py (its `level` is only the burden, to sort by)."""
import json, random, sys, time
from concurrent.futures import ThreadPoolExecutor
import forward, graphs
out, speed, seconds, each, starts = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5:]; S = graphs.Space(forward.EXE, *map(int, speed.split('/'))); found = [{}, {}]
begin = [(S.inner(graphs.look(forward.EXE, f)[0]), graphs.look(forward.EXE, f)[1], f) for f in starts]; own = {graphs.text(S.graph(b[0])) for b in begin}
def go(i):
    rng = random.Random(i); end = time.time() + seconds; n = 0
    while time.time() < end:
        n += 1; start, load, f = begin[n % len(begin)]; one = S.child(start, rng, load); many = rng.randrange(2)
        if one and many: one = S.child(one, rng, load) if len(one[0]) == len(load) else None
        if not one or not graphs.whole(S.graph(one)): continue
        k = graphs.text(S.graph(one))
        if k in own or k in found[0] or k in found[1]: continue
        e = graphs.estimate(forward.EXE, S.graph(one))
        if e: found[many][k] = e['burden'], S.graph(one), f
with ThreadPoolExecutor(13) as p: list(p.map(go, range(13)))
with open(out, 'w') as o:
    for many in (0, 1):
        for f in starts:
            mine = sorted((x for x in found[many].values() if x[2] == f), key=lambda x: x[0]); print(many + 1, 'changes', f.split('/')[-1], len(mine), 'graphs', [round(x[0], 2) for x in mine[:5]], flush=True)
            for y, G, _ in mine[:each]: o.write(json.dumps(dict(words=G[0], a=[[v, k, s, c] for (v, k, s), c in sorted(G[1].items())], level=y, back=f'{f[-12:-6]} +{many + 1}')) + '\n')
