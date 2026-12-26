"""One chain of pushes for every start (6 at 3.33 bps, 5 at 3), all alike, so that the backs form a ring: wheel.py EXE MOVES CYCLE MINUTES STEPS SEEDS BUILD LONG[,LONG..] [PLACES..]
Each back segment is only pulled: one move by its own second segment, the others by one of the first two or three segments (its place: 0 is a back segment) of the chains that start at the right time. Every choice of places is estimated, the lightest BUILD of each length are built, and those that PLACES names, like 120. All other segments are pushed by the one before them,
and the next one pulls them back once, as in ladder.py. Logs to out/wheel.jsonl."""
import itertools, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
def graph(m, C, long, places):
    """places: {move: place of the segment that pulls it, in every chain}."""
    N = C // 2; own = next(k for k in range(1, m + 1) if (2 * k + 4) % C == 0); at = lambda q, i: q % N * long + i; words = [''.join('1' if (t - 2 * q + 4 * i) % C in range(0, 2 * m, 2) else '0' for t in range(C)) for q in range(N) for i in range(long)]; arrows = {}
    for q in range(N):
        for i in range(long):
            if i < long - 1: arrows[at(q, i), 'pull', at(q, i + 1)] = 1
            if i: arrows[at(q, i), 'push', at(q, i - 1)] = m - (i < long - 1)
        for k, d in places.items():
            if k != own: arrows[at(q, 0), 'pull', at(q + k + 2 * d, d)] = 1
    return words, arrows
def main():
    exe, m, C = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); minutes, steps, seeds, number = float(sys.argv[4]), *map(int, sys.argv[5:8]); end = time.time() + 60 * minutes; own = next(k for k in range(1, m + 1) if (2 * k + 4) % C == 0); jobs = []; best = {}
    for long in map(int, sys.argv[8].split(',')):
        graphs = {f'{C // 2}x{long} pulled from {"".join(map(str, d))}': graph(m, C, long, dict(zip([k for k in range(1, m + 1) if k != own], d))) for d in itertools.product(range(min(3, long)), repeat=m - 1)}
        with ThreadPoolExecutor(5) as pool: said = dict(zip(graphs, pool.map(lambda n: screen.estimate(exe, graphs[n]), graphs)))
        good = sorted((n for n in said if said[n] < 900), key=said.get); print(f'{10 * m / C:.2f} bps, {C // 2} chains of {long}: {len(graphs)} graphs, {len(good)} possible, said {[round(said[n], 1) for n in good[:number]]} to {round(said[good[-1]], 1) if good else ""}', flush=True); jobs += [(s, n, graphs[n], said[n]) for n in good[:number] + [n for n in good[number:] if n.split()[-1] in sys.argv[9:]] for s in range(1, seeds + 1)]
    def one(job):
        seed, n, g, says = job
        if time.time() > end: return
        f = os.path.join(here, 'out', f"w{m}_{C}_{n.replace(' ', '_')}_{steps}_{seed}"); l = screen.build(exe, g, steps, seed, f); w = screen.worth(l) if l else 999
        with open(os.path.join(here, 'out', 'wheel.jsonl'), 'a') as log: log.write(json.dumps(dict(name='wheel ' + n, moves=m, cycle=C, seed=seed, steps=steps, said=says, loads=l, worth=w, text=screen.text(g), flyer=os.path.basename(f) + '.flyer')) + '\n')
        best.setdefault(n, []).append((w, seed, l, says))
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, sorted(jobs, key=lambda j: j[0])))
    for n, got in sorted(best.items(), key=lambda b: min(b[1])[0]): w, s, l, says = min(got); print(f'{n}: said {says:.1f} worth {w:.2f} (of {len(got)}) seed {s}:', *l or ['nothing'], flush=True)
if __name__ == '__main__': main()
