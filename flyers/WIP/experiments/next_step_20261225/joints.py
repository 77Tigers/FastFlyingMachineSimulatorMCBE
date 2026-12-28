"""How many joints are different after a flyer was heated and cooled again? joints.py GRAPH.t FOLDER(of again.py) STARTS TRIES CONFIG..   A joint is a pair of partners; it is different if they lie more than 1 block differently
beside each other (middle of their glue), or if the pistons between them share the moves another way. Every try goes to FOLDER/joints.jsonl."""
import again; from again import *; again.exe = os.path.join(R, 'target', 'release', 'gc-anew3.exe')
if __name__ == '__main__':
    file, folder, starts, count, configs = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5:]
    made = {s: l for s in range(1, starts + 1) if (l := json.load(open(f'{folder}/s{s}.json')))}; out = f'{folder}/joints.jsonl'; old = [json.loads(l) for l in open(out)] if os.path.exists(out) else []; done = {(r['config'], r['start'], r['n']) for r in old}
    def one(job):
        c, s, n = job; k, hot, after, where = c.split(','); said = run(file, '--steps', 1, '--seed', 8000 + n, '--from', f'{folder}/s{s}.flyer', env=dict(ANEW=k, HOT=hot, AFTER=after, WHERE=where, GROW=1)); got = tries(said); j = re.findall(r'^JOINTS (\d+) (\S+)$', said, re.M)
        return dict(config=c, start=s, n=n, begin=made[s], end=got[-1]['end'], shared=int(j[-1][0]), moved=[float(x) for x in j[-1][1].split(',')]) if got and got[-1]['end'] else None
    jobs = [(c, s, n) for c in configs for s in made for n in range(count) if (c, s, n) not in done]
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 14))) as pool: new = [r for r in pool.map(one, jobs) if r]
    with open(out, 'a') as f: f.writelines(json.dumps(r) + '\n' for r in new)
    print(f'{"k,hot,after,where":20} joints moved > 1 block, > 2 blocks | at least 0.3 lighter: joints moved > 1 (middle, a tenth has less than, a tenth more than)')
    for c in configs:
        r = [x for x in old + new if x['config'] == c]; m = [sum(v > 1 for v in x['moved']) for x in r]; far = [sum(v > 2 for v in x['moved']) for x in r]; good = [a for a, x in zip(m, r) if weight(x['end']) - weight(x['begin']) < -.3]
        print(f'{c:20} {np.mean(m):4.1f}, {np.mean(far):4.1f} of {len(r[0]["moved"])} | {len(good)} of {len(r)}: ' + (f'{np.median(good):.0f} ({np.quantile(good, .1):.0f} to {np.quantile(good, .9):.0f})' if good else ''))
