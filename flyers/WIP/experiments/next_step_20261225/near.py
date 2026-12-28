"""How much of a flyer must be loose for it to get lighter? near.py GRAPH.t FOLDER(of again.py) STARTS TRIES HEAT STEPS PART ANEW HOPS..   PART neighbouring segments at a random place are chosen, ANEW = 1: they come out and go back in, 0: they stay.
Only pistons of segments at most so many joints away may move; `all` = everything. Placements that would move another piston do not count. Every try goes to FOLDER/near.jsonl."""
import again; from again import *; again.exe = os.path.join(R, 'target', 'release', 'gc-anew4.exe')
if __name__ == '__main__':
    file, folder, starts, count, heat, steps, part, anew, hops = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), *sys.argv[5:9], sys.argv[9:]
    made = {s: l for s in range(1, starts + 1) if (l := json.load(open(f'{folder}/s{s}.json')))}; out = f'{folder}/near.jsonl'; key = lambda r: (r['heat'], r['steps'], r['part'], r['anew'], r['hops'], r['start'], r['n']); lock = threading.Lock()
    done = {key(json.loads(l)) for l in open(out)} if os.path.exists(out) else set()
    def one(job):
        h, s, n = job; where = 'all' if h == 'all' else 'near' + h; said = run(file, '--steps', 1, '--seed', 9000 + n + 100 * s, '--from', f'{folder}/s{s}.flyer', env=dict(ANEW=part, HOT=heat, AFTER=steps, WHERE=where, GROW=1, **({} if anew == '1' else dict(KEEP=1))))
        got, free, j = tries(said), re.findall(r'^FREE (\d+) (\d+) (\d+)$', said, re.M), re.findall(r'^JOINTS (\d+) (\S+)$', said, re.M)
        r = dict(heat=heat, steps=steps, part=part, anew=anew, hops=h, start=s, n=n, begin=made[s], end=got[-1]['end'] if got else None)
        if r['end']: r |= dict(free=int(free[-1][0]), wasted=int(free[-1][1]), taken=int(free[-1][2]), moved=[float(x) for x in j[-1][1].split(',')])
        with lock, open(out, 'a') as f: f.write(json.dumps(r) + '\n')
    jobs = [j for n in range(count) for h in hops for s in made if (heat, steps, part, anew, h, s, n) not in done for j in [(h, s, n)]]
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 14))) as pool: list(pool.map(one, jobs))
    rows_ = [json.loads(l) for l in open(out)]; print(f'{folder}, heat {heat}, {steps} placements, {part} segments {"anew" if anew == "1" else "chosen, nothing out"}\nhops: segments that may move | gain | memory | joints moved > 1 | placements given back per one that counts, changes taken, whole / tries')
    for h in hops:
        r = [x for x in rows_ if (x['heat'], x['steps'], x['part'], x['anew'], x['hops']) == (heat, steps, part, anew, h)]; ok = [x for x in r if x['end']]; m = slope([(x['start'], weight(x['begin']), weight(x['end'])) for x in ok]); n = len(made[min(made)])
        print(f'{h:>4}: {n if h == "all" else np.mean([x["free"] for x in ok]):4.1f} of {n} | {m[2]:+.2f} +- {m[3]:.2f} | {m[0]:+.2f} +- {m[1]:.2f} | {np.mean([sum(v > 1 for v in x["moved"]) for x in ok]):4.1f} | {np.mean([x["wasted"] for x in ok]) / int(steps):.1f}, {np.mean([x["taken"] for x in ok]):.0f}, {len(ok)} / {len(r)}')
