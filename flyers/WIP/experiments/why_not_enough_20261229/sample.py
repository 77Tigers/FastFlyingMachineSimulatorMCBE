"""Random graphs of 10 to 40 segments from the database of builds, for `tune` and `held` of compare.py: so many per speed, each at most 5 above the lowest PL of its speed. They are written once, to graphs/."""
import collections, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *4 * ['..'])); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers', 'data')]
import builds, graphs
rnd = random.Random(20261229); by = collections.defaultdict(dict)
for w, a, loads, pl, speed, shape in builds.Builds().db.execute("select words, arrows, loads, min(pl), speed, shape from builds join graphs on graphs.id = graph where words != '' and segments between 10 and 40 group by shape"): by[speed][shape] = (w.split(), a, pl)
import json
for speed, all in sorted(by.items()):
    low = min(p for _, _, p in all.values()); good = [g for _, g in sorted(all.items()) if g[2] <= low + 5]; print(speed, len(all), low, len(good))
    if len(good) < 8: continue
    for k, (w, a, pl) in enumerate(rnd.sample(good, 5 if speed in (2.5, 3.0, 3.33) else 3)):
        g = (w, {(v, kind, s): m for v, kind, s, m in json.loads(a)}); name = f"{'tune' if k < (2 if speed in (2.5, 3.0, 3.33) else 1) else 'held'}_{round(speed * 100)}_{len(w)}_{k}"
        with open(f'{HERE}/graphs/{name}.t', 'w', newline='\n') as f: f.write(graphs.text(g))
