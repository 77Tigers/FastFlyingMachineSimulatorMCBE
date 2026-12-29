"""The pistons of one arrow (from, to, push or pull) that stand together, in flyers of the bank and in built ones (out/made, of features.py): how many share their power, stand at the same x, how far apart they are. joints.py EXE(describe)"""
import collections, glob, itertools, json, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare
exe = os.path.abspath(sys.argv[1]); names = compare.BANK['tune'].split() + compare.BANK['held'].split()
def read(n, path):
    said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', '15000', '--builders', '1'], capture_output=True, text=True, env=dict(os.environ, HINT=path, HINT_KIND='place', SHOW='5')).stdout.splitlines()
    return [json.loads(l[2:]) for l in said if l[:2] == 'P ']
def look(job):
    P = read(*job); by = collections.defaultdict(list); f = collections.defaultdict(list)
    for p in P: by[p['to'], p['from'], p['pull']].append(p)
    for (to, fr, pull), ps in by.items():
        k = len(ps)
        if k < 2: continue
        f['size'].append(k); f['powers'].append(len({p['power'] for p in ps})); f['one power'].append(f['powers'][-1] == 1); f['same x'].append(len({p['at'][2] for p in ps}) == 1)
        f['spread x'].append(max(p['at'][2] for p in ps) - min(p['at'][2] for p in ps))
        a = [p['at'] for p in ps]; f['lanes apart'].append(st.mean(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in itertools.combinations(a, 2)))
        hold = {(q[0], tuple(x + d for x, d in zip(p['at'], q[1:]))) for p in ps for q in p['needs'][1:]}; f['one holder'].append(len(hold) == 1); f['holders'].append(len(hold))
        front = {tuple(x + d for x, d in zip(p['at'], p['needs'][0][1:])) for p in ps}; f['fronts'].append(len(front))
        f['same contact'].append(len({p['contact'] for p in ps}) == 1)
    return {k: st.mean(v) for k, v in f.items()}
with ThreadPoolExecutor(8) as pool:
    good = [g for g in pool.map(look, [(n, compare.bank(n)) for n in names]) if g]; built = [g for g in pool.map(look, [(n, p) for n in names for p in glob.glob(f'{compare.HERE}/out/made/{n}_*.flyer')[:4]]) if g]
for k in good[0]: print(f'{k:14} bank {st.mean(g[k] for g in good):.2f} built {st.mean(g[k] for g in built):.2f}')
