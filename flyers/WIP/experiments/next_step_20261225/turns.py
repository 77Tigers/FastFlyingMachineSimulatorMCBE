"""Small places loosened one after another, or everything at once? turns.py GRAPH.t FOLDER(of again.py) STARTS TRIES HEAT STEPS WAY..   WAY is turns,hops: STEPS placements in so many turns, in each one another random segment and what lies at most so many joints
from it may move (hops = all: everything). Every turn cools from HEAT to 0. Results in FOLDER/turns.jsonl."""
import tempfile, again; from again import *; again.exe = os.path.join(R, 'target', 'release', 'gc-anew4.exe')
if __name__ == '__main__':
    file, folder, starts, count, heat, steps, ways = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], int(sys.argv[6]), sys.argv[7:]; tmp = tempfile.mkdtemp(); lock = threading.Lock(); out = f'{folder}/turns.jsonl'
    made = {s: l for s in range(1, starts + 1) if (l := json.load(open(f'{folder}/s{s}.json')))}; key = lambda r: (r['heat'], r['steps'], r['way'], r['start'], r['n']); done = {key(json.loads(l)) for l in open(out)} if os.path.exists(out) else set()
    def one(job):
        way, s, n = job; turns, hops = way.split(','); now, loads = f'{folder}/s{s}.flyer', []
        for i in range(int(turns)):
            new = f'{tmp}/{way.replace(",", "_")}_{s}_{n}_{i % 2}.flyer'; got = tries(run(file, '--steps', 1, '--seed', 20000 + 1000 * s + 100 * n + i, '--from', now, '-o', new, env=dict(ANEW=1, KEEP=1, HOT=heat, AFTER=steps // int(turns), WHERE='all' if hops == 'all' else 'near' + hops, GROW=1)))
            if not got: return
            now = new; loads.append(got[-1]['end'])
        with lock, open(out, 'a') as f: f.write(json.dumps(dict(heat=heat, steps=steps, way=way, start=s, n=n, begin=made[s], loads=loads, end=loads[-1])) + '\n')
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 14))) as pool: list(pool.map(one, [(w, s, n) for n in range(count) for w in ways for s in made if (heat, steps, w, s, n) not in done]))
    rows_ = [json.loads(l) for l in open(out)]; print(f'{folder}, heat {heat}, {steps} placements in all\nturns,hops | gain | memory | tries')
    for w in ways: r = [x for x in rows_ if (x['heat'], x['steps'], x['way']) == (heat, steps, w)]; m = slope([(x['start'], weight(x['begin']), weight(x['end'])) for x in r]); print(f'{w:>6} | {m[2]:+.2f} +- {m[3]:.2f} | {m[0]:+.2f} +- {m[1]:.2f} | {len(r)}')
