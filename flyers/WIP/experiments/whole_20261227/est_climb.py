"""Changes a graph thousands of times and only asks the estimate, builds nothing: est_climb.py MOVES/CYCLE SECONDS SEED OUT_PREFIX HEAT START.. (flyers or .t; one is chosen per run)
Writes the best graphs of the run that differ in their estimated loads, OUT_PREFIX_SEED_k.t"""
import math, os, random, sys, time; from thin import graphs, EXE, loop, partners, roots; from evolve import then; from strain import strain
PULL = float(os.environ.get('PULL', 0))  # how much a graph pays for links that pull it apart (strain.py)
speed, seconds, seed, out, hot = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4], float(sys.argv[5]); rng = random.Random(seed); S = graphs.Space(EXE, *map(int, speed.split('/'))); f = rng.choice(sys.argv[6:])
g = graphs.read(EXE, f) if f.endswith('.flyer') else graphs.parse(open(f).read()); at = S.inner(g); many = float(os.environ.get('MANY', 0))
def cheap(inner):
    """What a graph pays before the estimate is asked. PULL: for links that pull it apart; MANY: for each partner more than two of whoever is pushed (a root, only pulled, may have as many as it makes moves)."""
    n = len(inner[0]); total, per, _ = strain(S, *inner, each=True); y = PULL * (math.sqrt(total) + math.sqrt(per.max()))
    if many: R = set(roots(n, inner[1])); y += many * sum(max(0, len(x) - (S.m if v in R else 2)) for v, x in enumerate(partners(n, inner[1]))) + 50 * loop(n, inner[1])
    return y
E = lambda l: (lambda y: y[0] + .3 * y[1])(then(l)); paid = cheap(at)
loads = graphs.loads_of(EXE, g); now = E(loads) + paid; first = now; best = {}; n = tried = 0; began = time.time()
while time.time() - began < seconds:
    T = hot * (1 - (time.time() - began) / seconds) + .01; new = S.child(at, rng, loads)
    if not new or not graphs.whole(S.graph(new)): continue
    if rng.random() < .3 and not (new := S.child(new, rng, None)): continue
    h = S.graph(new); pays = cheap(new); tried += 1
    if pays > paid and rng.random() > math.exp((paid - pays) / T): continue  # first what costs nothing to ask
    if not graphs.whole(h): continue
    l = graphs.loads_of(EXE, h); n += 1
    if not l: continue
    y = E(l) + pays; left = now - paid; new_left = y - pays
    if new_left <= left or rng.random() < math.exp((left - new_left) / T): at, now, loads, paid = new, y, l, pays
    k = tuple(sorted(l, reverse=True)[:8])
    if len(best) < 60 or y < max(b[0] for b in best.values()):
        if k not in best or y < best[k][0]: best[k] = (y, h, l)
        if len(best) > 60: best.pop(max(best, key=lambda k: best[k][0]))
top = sorted(best.values(), key=lambda b: b[0])[:4]; print(f'seed {seed} {os.path.basename(f)} {tried} graphs, {n} estimated, from {first:.2f} to {top[0][0]:.2f}', [round(x, 1) for x in then(top[0][2])], len(top[0][2]), 'segments; roots', len(roots(len(top[0][1][0]), S.inner(top[0][1])[1])), 'strain', round(strain(S, *S.inner(top[0][1])), 1), 'partners', sorted((len(x) for x in partners(*(lambda i: (len(i[0]), i[1]))(S.inner(top[0][1])))), reverse=True)[:9], flush=True)
for k, b in enumerate(top): open(f'{out}_{seed}_{k}.t', 'w').write(graphs.text(b[1]))
