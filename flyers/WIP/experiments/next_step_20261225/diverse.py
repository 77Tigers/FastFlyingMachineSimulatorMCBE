"""Do builds that begin at different ends of a neutral choice give a lighter best flyer than builds that begin anywhere?
    diverse.py run EXE FATE.jsonl OUT.jsonl    the graphs of fate.py, 16 builds of each per way
    diverse.py show OUT.jsonl
Ways: `usual` the best of 3 layouts by the formula, as always; `none` any of 8; `drawn` and `handed`: 8 layouts sorted by that, build 1 takes the first, build 2 the second, .. . (EXE knows AIM and RANK, and prints BLOCKS at the end with END.)"""
import collections, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end
from choices import drawn_out, flyer, handed
WAYS = 'usual', 'none', 'drawn', 'handed'


def run(exe, log, out):
    exe, tmp, texts = os.path.abspath(exe), tempfile.mkdtemp(), list(dict.fromkeys(r['text'] for r in t.graphs.rows_of(log)))
    for i, text in enumerate(texts):
        with open(f'{tmp}/{i}.t', 'w') as f: f.write(text)

    def one(job):
        seed, i, way = job
        rank = (seed - 1) % 8 if seed <= 8 else 7 - (seed - 1) % 8  # the other way round the second time, as odd seeds begin with other flyers than even ones
        said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(12000 * texts[i].count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1', **({} if way == 'usual' else {'AIM': way, 'RANK': str(rank)})})
        blocks = next((json.loads(x[7:]) for x in said.stderr.splitlines() if x.startswith('BLOCKS')), None)
        with open(out, 'a') as f: f.write(json.dumps(dict(text=texts[i], seed=seed, way=way, rank=rank, loads=t.graphs.loads_in(said.stdout), flies='(0 problems)' in said.stdout, last=blocks)) + '\n')
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(s, i, w) for s in range(1, 17) for i in range(len(texts)) for w in WAYS]))


def show(out):
    rows = [r for r in t.graphs.rows_of(out) if r['flies'] and r['loads']]
    texts = list(dict.fromkeys(r['text'] for r in rows))
    of = collections.defaultdict(dict)
    for r in rows: of[r['text'], r['way']][r['seed']] = r
    print(len(rows), 'builds; best of 8 and a usual build, against `none` (weight, lower is lighter)')
    for way in WAYS:
        best, all_ = [], []
        for x in texts:
            a, b = of[x, way], of[x, 'none']
            for lot in (range(1, 9), range(9, 17)):
                both = [s for s in lot if s in a and s in b]
                if len(both) < 8: continue
                p, q = ([end(o[s]['loads']) for s in both] for o in (a, b)); best.append(min(p) - min(q)); all_.append(np.mean(p) - np.mean(q))
        if best: print(f'{way:8} best of 8 {np.mean(best):+.3f} +- {np.std(best, ddof=1) / len(best) ** .5:.3f}   a build {np.mean(all_):+.3f} +- {np.std(all_, ddof=1) / len(all_) ** .5:.3f}   ({len(best)} lots)')
    for way, f in (('drawn', drawn_out), ('handed', handed)):
        rank, shape, weight = [], [], []
        for x in texts:
            some = [r for r in of[x, way].values() if r['last']]
            if len(some) < 8: continue
            v, w = np.array([f(flyer(r, 'last')) for r in some]), np.array([end(r['loads']) for r in some])
            rank += [r['rank'] for r in some]; shape += list((v - v.mean()) / v.std()); weight += list((w - w.mean()) / w.std())
            other = [f(flyer(r, 'last')) for r in of[x, 'none'].values() if r['last']]
            print(f'   {way}: spread at the end {v.std():.3f}, with none {np.std(other):.3f}')
        if rank: print(f'{way}: the rank at the start goes with the shape at the end {np.corrcoef(rank, shape)[0, 1]:+.2f}, with the end weight {np.corrcoef(rank, weight)[0, 1]:+.2f} (luck {1 / len(rank) ** .5:.2f})')


if __name__ == '__main__': dict(run=run, show=show)[sys.argv[1]](*sys.argv[2:])
