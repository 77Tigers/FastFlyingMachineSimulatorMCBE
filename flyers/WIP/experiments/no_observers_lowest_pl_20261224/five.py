"""redstone.py for chosen sets of words: five.py PL LIMIT TOTAL SET ..    SET: the tick at which each segment moves, like 24044; cycle 6, all kinds of glue"""
import sys, time, itertools, random
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import redstone as R
SIDE = int(__import__('os').environ.get('SIDE', 3))
def job(a):
    pl, limit, S, g = a; return S, g, R.T.ask([''.join('1' if t == int(m) else '0' for t in range(6)) for m in S], [x == 's' for x in g], pl, f'{R.HERE}/runs/pl{pl}_{S}_{g}.flyer', limit, 1, SIDE, 6)
if __name__ == '__main__':
    pl, limit, total = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); began = time.time(); out = {}
    # segments with the same word are the same when they swap their glue
    todo = [(pl, limit, S, ''.join(g)) for S in sys.argv[4:] for g in itertools.product('s', *['sh'] * (len(S) - 1)) if all(not (S[i] == S[i + 1] and g[i] < g[i + 1]) for i in range(len(S) - 1))]
    random.Random(2).shuffle(todo); it = iter(todo); live = set()
    with ProcessPoolExecutor(4, initializer=R.start, initargs=(0,)) as pool:
        while True:
            while len(live) < 4 and time.time() - began < total and (j := next(it, None)): live.add(pool.submit(job, j))
            if not live: break
            done, live = wait(live, return_when=FIRST_COMPLETED)
            for d in done:
                S, g, r = d.result(); out.setdefault((S, r[0]), []).append(g)
                if r[0] == 'yes': print(S, g, r, flush=True)
    for k, v in sorted(out.items()): print(*k, len(v), ' '.join(v))
    print(sum(map(len, out.values())), 'of', len(todo), f'{time.time() - began:.0f} s')
