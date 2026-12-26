"""The best rule of rules.py: every segment pushes the next one, which pulls it back once ("ladder"), with roots that are only pulled. ladder.py EXE MOVES CYCLE MINUTES STEPS SEEDS LONG[,LONG..] [roots]
LONG: segments of each chain, which may differ (8 or 8+5). roots: also those where one move of one root is pulled by the second nearest, not the nearest. Logs to out/ladder.jsonl, prints what each length is worth."""
import itertools, json, math, os, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen, rules
def graph(m, C, longs, root):
    back = next(k for k in range(1, m + 1) if (2 * k + 4) % C == 0)  # the move of a segment that the next one can pull: that one starts 4 ticks earlier
    S = rules.starts(C, max(longs)); g = rules.graph(m, C, max(longs), ((back, 0),), root)
    if not g: return None
    keep = [r * max(longs) + i for r in range(len(S)) for i in range(longs[r])]; at = {v: n for n, v in enumerate(keep)}; words, a = g; arrows = {}
    for (v, k, s), n in a.items():
        if v not in at: continue
        if s not in at:  # the pull of one that is not there: the push makes that move too, but a root has nobody else
            if v % max(longs) == 0: return None
            k, s = 'push', v - 1
        arrows[at[v], k, at[s]] = arrows.get((at[v], k, at[s]), 0) + n
    return [words[v] for v in keep], arrows
def main():
    exe = os.path.abspath(sys.argv[1]); m, C = int(sys.argv[2]), int(sys.argv[3]); minutes, steps, seeds = float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); end = time.time() + 60 * minutes; count = len(rules.starts(C, 1)); jobs = []
    nearest = [[(k, 0) for k in range(1, m + 1)] for _ in range(count)]; choices = [nearest]
    if 'roots' in sys.argv: choices += [[[(k, int((q, k) == (r, move))) for k in range(1, m + 1)] for q in range(count)] for r in range(count) for move in range(1, m + 1)]
    for text in sys.argv[7].split(','):
        longs = [int(x) for x in text.split('+')]; longs = longs * count if len(longs) == 1 else longs
        for c in choices:
            g = graph(m, C, longs, c)
            if g: jobs += [(seed, f"{'+'.join(map(str, longs))} root {'-'.join(''.join(str(n) for _, n in one) for one in c)}", g) for seed in range(1, seeds + 1)]
    jobs.sort(key=lambda j: j[0]); best = {}
    def one(job):
        seed, name, g = job
        if time.time() > end: return
        f = os.path.join(here, 'out', f"l{m}_{C}_{name.replace(' ', '_')}_{steps}_{seed}"); l = screen.build(exe, g, steps, seed, f); w = screen.worth(l) if l else 999
        with open(os.path.join(here, 'out', 'ladder.jsonl'), 'a') as log: log.write(json.dumps(dict(name='ladder ' + name, moves=m, cycle=C, seed=seed, steps=steps, loads=l, worth=w, text=screen.text(g), flyer=os.path.basename(f) + '.flyer')) + '\n')
        best.setdefault(name, []).append((w, seed, l))
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, jobs))
    for name, got in sorted(best.items(), key=lambda b: min(b[1])[0]): w, s, l = min(got); print(f'{10 * m / C:.2f} bps {name}: worth {w:.2f} (of {len(got)}: {sorted(round(x[0], 1) for x in got)}) seed {s}:', l, flush=True)
if __name__ == '__main__': main()
