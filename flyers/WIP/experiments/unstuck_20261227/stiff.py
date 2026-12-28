"""1: how stiff is a flyer? A group of segments goes k blocks away by force, the cut joints are repaired, and then everything gets RELAX placements without heat. What does it cost, does it stay there or spring back?   stiff.py FLYERS GROUPS RELAX"""
import sys, random; from lab import *; import groups
EXE2 = EXE.replace('gc-lab.exe', 'gc-lab2.exe')
if __name__ == '__main__':
    flyers, count, relax = map(int, sys.argv[1:4]); path = f'{OUT}/stiff.jsonl'; lock = threading.Lock(); done = {json.dumps(r['key'][:5]) for r in rows('stiff')}
    def one(job):
        g, kind, s = job; key = [g, kind, s, count, relax]
        if json.dumps(key) in done: return
        some = random.Random(s).sample(dict(one=groups.one, chance=groups.chance, springs=groups.springs)[kind](g), min(count, arrows(g)[1]))
        said = subprocess.run([EXE2, 'lab', timing(g), f'{OUT}/stuck/{g}_{s}.flyer', '--groups', groups.text(some), '--far', '-3,-2,-1,0,0,1,2,3', '--repair', '8', '--relax', str(relax), '--seed', str(s)], capture_output=True, text=True).stdout
        with lock, open(path, 'a') as f:
            for line in said.splitlines():
                r = json.loads(line); axis, inside = r['axis'], [i in r['group'] for i in range(len(r['begin']))]; new = dict(key=key, group=r['group'], axis=axis, by=r['by'], begin=r['begin'], after=r['after'], relaxed=r.get('relaxed'))
                if r['after']: off = lambda shape: (lambda m: m[inside, axis].mean() - m[np.logical_not(inside), axis].mean())(np.array(shape['middle'])); new['stayed'] = off(r['last']) - off(r['shape'])
                f.write(json.dumps(new) + '\n')
    with ThreadPoolExecutor(14) as pool: list(pool.map(one, [(g, k, s) for g in GRAPHS for k in ('one', 'chance', 'springs') for s in starts(g)[:flyers]]))
    print('graph group  | blocks: did it fit | weight after repair (middle, best tenth) | after relaxing (middle, best tenth) | lighter than before | stayed there (blocks, middle)')
    for g in GRAPHS:
        for k in ('one', 'chance', 'springs'):
            for by in (0, 1, 2, 3):
                r = [x for x in rows('stiff') if x['key'][:2] == [g, k] and x['key'][3:] == [count, relax] and abs(x['by']) == by]; ok = [x for x in r if x['after']]
                if not ok: continue
                a, b = ([weight(x[w]) - weight(x['begin']) for x in ok] for w in ('after', 'relaxed')); stay = [x['stayed'] * (np.sign(x['by']) or 1) for x in ok]
                print(f'{g:4} {k:8} {by}: {len(ok) / len(r):4.0%} of {len(r)} | {np.median(a):+.2f} {np.quantile(a, .1):+.2f} | {np.median(b):+.2f} {np.quantile(b, .1):+.2f} | {np.mean(np.array(b) < -1e-9):5.1%} | {np.median(stay):.2f}')
