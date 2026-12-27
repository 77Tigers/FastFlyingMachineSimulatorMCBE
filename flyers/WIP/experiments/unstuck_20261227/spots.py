"""5: heat only where it is bad? Flyers that cold changes make no lighter (stuck), 16,000 placements from HEAT to 0. Hot, and the only places that are looked at: everything; the heaviest segments; the shortest loop of arrows through the heaviest one; as many connected segments as that loop, by chance.   spots.py SEEDS HEAT.."""
import sys, random, collections; import lab, sched; from sched import *
lab.EXE = lab.EXE.replace('gc-lab4.exe', 'gc-lab9.exe')
def loop(g, s):
    """The shortest loop of partners through s: a way from one neighbour back to s that does not use the first joint."""
    a, n = arrows(g); near = collections.defaultdict(set); [(near[v].add(q), near[q].add(v)) for v, q, _ in a]; best = None
    for first in sorted(near[s]):
        came = {first: None}; line = [first]
        while line and s not in came:
            p = line.pop(0)
            for q in sorted(near[p]):
                if q not in came and (p, q) != (first, s): came[q] = p; line.append(q)
        if s in came:
            way = [s]; p = came[s]
            while p is not None: way.append(p); p = came[p]
            if not best or len(way) < len(best): best = way
    return sorted(best or [s])
def group(g, size, rng):
    a, n = arrows(g); near = collections.defaultdict(set); [(near[v].add(q), near[q].add(v)) for v, q, _ in a]; out = {rng.randrange(n)}
    while len(out) < size: out.add(rng.choice(sorted(set().union(*(near[i] for i in out)) - out)))
    return sorted(out)
if __name__ == '__main__':
    seeds, heats = int(sys.argv[1]), sys.argv[2:]; made = {tuple(r['key']): r['end'] for r in rows('stuck')}; jobs = []
    for g in ('core', 'n3', 'n4'):
        for s in starts(g):
            l = made[g, s]; n = len(l); top = [i for i in range(n) if l[i] == max(l)]
            for k in range(seeds):
                rng = random.Random(100 * s + k); ring = loop(g, rng.choice(top))
                for w, hot in (('all', range(n)), ('heaviest', top), ('loop', ring), ('chance', group(g, len(ring), rng))):
                    for h in heats: jobs.append(([g, s, k, w, h], g, f'{OUT}/stuck/{g}_{s}.flyer', ['--phases', f'16000:{h}:0:' + ','.join('1' if i in hot else '0' for i in range(n)), '--growth', '1.6,1.6', '--seed', 100 * k + s]))
    got = run('spots', jobs, slim=lambda r: dict(begin=r['begin'], end=r['end'], best=r['best']))
    for h in heats:
        for w in ('all', 'heaviest', 'loop', 'chance'):
            line = f'heat {h:>4} {w:9}'
            for g in ('core', 'n3', 'n4'):
                r = [x for x in got if 'best' in x and x['key'][0] == g and x['key'][3:] == [w, h]]; a, b = (per_start([(x['key'][1], f(x['best']) - f(x['begin'])) for x in r]) for f in (level, weight)); line += f' | {g}: level {a[0]:+.2f} +- {a[1]:.2f}, weight {b[0]:+.2f} +- {b[1]:.2f}'
            print(line, flush=True)
