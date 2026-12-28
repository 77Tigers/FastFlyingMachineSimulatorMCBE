"""Two or more of the lightest known flyers side by side as a start for copies.py: double.py EXE SPEED COPIES LATER OUT.jsonl [HOW MANY GRAPHS]
Every copy is LATER ticks behind the one before. Nothing links them yet, so the loads are those of the one flyer; copies.py then lets them give each other start times."""
import glob, json, os, sys; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step, copies
exe, speed, k, d, out = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; many = int(sys.argv[6]) if len(sys.argv) > 6 else 8; m, c = map(int, speed.split('/')); space = copies.Copies(exe, m, c); best = {}
for f in glob.glob(os.path.join(ROOT, 'flyers/WIP/experiments/*/out/**/*.jsonl'), recursive=True):
    for r in graphs.rows_of(f) if os.path.getsize(f) < 3e8 else ():
        if isinstance(r, dict) and r.get('moves') == m and r.get('cycle') == c and r.get('loads') and r.get('text'):
            level = next_step.level(r['loads']); old = best.get(r['text']); best[r['text']] = (level, r) if not old or level < old[0] else old
done = 0
with open(out, 'w') as log:
    for level, r in sorted(best.values(), key=lambda x: x[0]):
        got = super(copies.Copies, space).inner(graphs.parse(r['text']) if hasattr(graphs, 'parse') else graphs.read(r['text']))
        if not got: continue
        words, made = got; g = space.graph(space.unfold(k, d, (words, {x: (how, 0, s) for x, (how, s) in made.items()}))); print(round(level, 2), len(words), r.get('flyer'), flush=True)
        log.write(json.dumps(dict(name=f'{k} copies', moves=m, cycle=c, size=k * len(words), loads=r['loads'] * k, steps=r.get('steps'), seconds=r.get('seconds'), text=graphs.text(g))) + '\n'); done += 1
        if done == many: break
