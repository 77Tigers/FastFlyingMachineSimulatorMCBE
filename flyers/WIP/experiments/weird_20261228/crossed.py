"""Two copies of one flyer at the same time that swap partners: crossed.py EXE OUT MINUTES JOBS --speed M/C [--graphs 4] [--links 1,2,3] [--of N] [--steps 12000] [--again N]
Every segment keeps its kinds of partners, only some links go to the twin instead of to its own copy. So nobody gets more to do, but the two stand beside each other and can share redstone. --of 1: the single flyers, as a control."""
import glob, json, random, helix, copies; from helix import graphs
import next_step
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--graphs', type=int, default=4); add('--links', type=helix.many, default=[1, 2, 3]); add('--tries', type=int, default=8); add('--of', type=int, default=2)
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); m, c = map(int, a.speed.split('/')); S = copies.Copies(a.exe, m, c); rng = random.Random(a.seed); best = {}
    for f in glob.glob(helix.ROOT + '/flyers/WIP/experiments/*/out/**/*.jsonl', recursive=True):
        for r in graphs.rows_of(f) if helix.os.path.getsize(f) < 3e8 else ():
            if isinstance(r, dict) and r.get('moves') == m and r.get('cycle') == c and r.get('loads') and r.get('text'): best[r['text']] = min(best.get(r['text'], 99), next_step.level(r['loads']))
    all_ = []; sizes = []
    for text in sorted(best, key=best.get):
        inner = S.inner(graphs.parse(text))
        if not inner or len(inner[0]) in sizes: continue
        words, made = inner; sizes.append(len(words)); name = f'{best[text]:.2f} {len(words)}'
        if a.of == 1: all_.append((name, S.graph(inner)))
        for n in a.links if a.of == 2 else ():
            for _ in range(a.tries):
                unit = {x: (how, (0, s)) for x, (how, s) in made.items()}
                for x in rng.sample(sorted({(v, how, s) for (v, _), (how, s) in made.items()}), n): unit.update({(v, t): (how, (1, s)) for (v, t), (how, s) in made.items() if (v, how, s) == x})
                g = S.graph(S.unfold(2, 0, (words, unit)))
                if graphs.whole(g): all_.append((f'{name} with {n} swapped', g))
        if len(sizes) == a.graphs: break
    helix.run(a, 'crossed', all_)
