"""Asks the estimate about every graph that was built, with the timing it was built with: ask.py OUT.jsonl MOST_PER_SOURCE. One line per graph and source: what the estimate says (loads, strain, expected) and all levels that were built, with the steps."""
import collections, json, os, random, sys; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]
import graphs, next_step, builds
EXE = os.path.join(ROOT, 'target/release/graph-construct.exe'); most = int(sys.argv[2]); B = builds.Builds(); by = collections.defaultdict(list)
for w, a, l, steps, src, speed in B.db.execute("select words, arrows, loads, steps, source, speed from builds join graphs on graphs.id = builds.graph where words != '' and how not like '%?'"): by[speed, src, w, a].append((steps, round(next_step.level(json.loads(l)), 3)))
groups = collections.defaultdict(list); [groups[k[:2]].append(k) for k in by]; rng = random.Random(1); todo = []
for g, ks in groups.items(): rng.shuffle(ks); todo += ks[:most] if len(ks) >= 40 else []
def ask(k):
    speed, src, w, a = k; g = w.split(), {(v, kind, s): int(m) for v, kind, s, m in json.loads(a)}; o = graphs.estimate(EXE, g)
    if not o: return None
    return dict(speed=speed, source=src, arrows=json.loads(a), words=g[0], loads=o['loads'], strain=o['strain'], expected=o['expected'], same='words' in o['timing'] and o['timing']['words'] == g[0], built=by[k])
with ThreadPoolExecutor(14) as p, open(sys.argv[1], 'w') as f: n = [bool(r) and f.write(json.dumps(r) + '\n') for r in p.map(ask, todo)]
print(len(todo), 'asked,', sum(map(bool, n)), 'answered')
