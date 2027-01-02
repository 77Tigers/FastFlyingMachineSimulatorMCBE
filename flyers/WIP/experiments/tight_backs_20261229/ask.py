"""What the estimate says of every graph that was built from nothing with 5,000 to 30,000 steps, with the levels that were built: ask.py OUT.jsonl. One line per graph and log."""
import collections, json, os, sys; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import graphs, next_step, builds
EXE = os.path.join(ROOT, 'target/release/graph-construct.exe'); by = collections.defaultdict(list)
for speed, src, shape, w, a, l, steps in builds.Builds().db.execute("select speed, source, shape, words, arrows, loads, steps from builds join graphs on graphs.id = builds.graph where words != '' and how not like '%?' and parent is null and steps between 5000 and 30000"): by[speed, src, shape, w, a].append((steps, round(next_step.level(json.loads(l)), 3)))
def ask(k):
    speed, src, shape, w, a = k; g = w.split(), {(v, kind, s): int(m) for v, kind, s, m in json.loads(a)}; o = graphs.estimate(EXE, g)
    return o and dict(speed=speed, source=src, shape=shape, arrows=json.loads(a), words=g[0], loads=o['loads'], strain=o['strain'], expected=o['expected'], burden=o['burden'], same='words' in o['timing'] and o['timing']['words'] == g[0], built=by[k])
with ThreadPoolExecutor(14) as p, open(sys.argv[1], 'w') as f: n = [bool(r) and f.write(json.dumps(r) + '\n') for r in p.map(ask, by)]
print(len(by), 'asked,', sum(map(bool, n)), 'answered')
