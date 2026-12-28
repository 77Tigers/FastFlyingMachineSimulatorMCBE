"""kick.py again and again: climb.py NAME.t OUT ROUNDS SEEDS STEPS HEAT FLYER..   Every round starts from the flyers with the fewest blocks above the next lower PL (as `graph-construct close` counts them, with the `extra` of the timing), KEEP=4 different ones. This is for builds of one graph, it does not choose graphs. All tries: OUT/climb.jsonl."""
import json, os, subprocess, sys; from concurrent.futures import ThreadPoolExecutor; from grow import EXE
t, out, rounds, seeds, steps, heat = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]), sys.argv[6]; os.makedirs(out, exist_ok=True); keep = int(os.environ.get('KEEP', 4)); extra = {int(l.split()[1]): int(l.split()[2]) for l in open(t) if l.startswith('extra')}
def one(j):
    r, f, s = j; o = f'{out}/{r}_{s}.flyer'; said = subprocess.run([EXE, 'lab', t, f, '--phases', f'{steps}:{heat}:0', '--growth', '1.6,1.6', '--shift', '20', '--seed', str(1000 * r + s), '-o', o], capture_output=True, text=True); d = json.loads(said.stdout) if said.stdout.startswith('{') else None; return d and (d['best'], o, f)
start = [(None, f, None) for f in sys.argv[7:]]; first = max([int(x.split('_')[0]) for x in os.listdir(out) if x.endswith('.flyer')], default=0) + 1; pool = start; pl = None
for r in range(first, first + rounds):
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 6))) as p: got = [g for g in p.map(one, [(r, pool[s % len(pool)][1], s) for s in range(seeds)]) if g]
    open(out + '/climb.jsonl', 'a').writelines(json.dumps(dict(round=r, loads=[x - extra.get(i, 0) for i, x in enumerate(l)], seen=l, file=o, start=f, steps=steps, heat=heat)) + '\n' for l, o, f in got)
    pool = [x for x in pool if x[0]] + got; pl = min(max(x[0]) for x in pool); over = lambda x: sum(max(0, v - pl + 1) for v in x[0]); new = []
    for x in sorted(pool, key=lambda x: (max(x[0]), over(x))):
        if x[0] not in [y[0] for y in new]: new.append(x)
    pool = new[:keep]; print(r, 'PL', pl, 'blocks above', pl - 1, [over(x) for x in pool], [x - extra.get(i, 0) for i, x in enumerate(pool[0][0])], pool[0][1], flush=True)
