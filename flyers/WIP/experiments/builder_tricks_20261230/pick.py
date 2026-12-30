"""The graphs that ../weight_forward_20261229/versus.py takes, as timings: pick.py SPEED COUNT -> out/SPEED_i.t"""
import os, random, sys; HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import builds, graphs, next_step
speed, many = sys.argv[1], int(sys.argv[2]); best = {}
for (w, a), l, _ in builds.Builds().rows(float(speed)):
    if l and len(l) == len(w): k = graphs.text((w, a)); best[k] = min(best.get(k, (99,)), (next_step.level(l), w, a), key=lambda x: x[0])
G = sorted(best.values(), key=lambda x: x[0]); G = random.Random(3).sample(G[:max(many, len(G) // 3)], min(many, len(G)))
for i, g in enumerate(G): open(f'{HERE}/out/{speed}_{i}.t', 'w').write(graphs.text(g[1:]))
