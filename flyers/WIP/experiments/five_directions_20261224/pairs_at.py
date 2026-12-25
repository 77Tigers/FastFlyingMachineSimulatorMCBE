"""Can two segments of a flyer be redone so that nothing weighs more than PL? pairs_at.py PL NEAR SECONDS PARALLEL FLYER..   For every flyer all pairs of a segment that is too heavy and one that touches it, with NEAR blocks of room.
Only flyers with one heavy segment (or images of it), or whose heavy ones are the pair, can get there. "none" is a proof within that room."""
import sys, os, re, json, subprocess, time, collections
from concurrent.futures import ThreadPoolExecutor
root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)); sys.path.insert(0, root + '/tools'); import exact_layout as X
exe = root + '/target/release/graph-construct.exe'; pl, near, seconds, parallel = map(int, sys.argv[1:5]); jobs = []
for f in sys.argv[5:]:
    w = json.loads(subprocess.run([exe, 'world', f], capture_output=True, text=True).stdout); W = X.World(w); turns = X.symmetry(w, W); n = len(W.segments); home = lambda s: min(g.names[s] for g in turns)
    loads = list(map(int, re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'check', f], capture_output=True, text=True).stdout + subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout)[1].split(', ')))
    links = collections.defaultdict(set)
    for q in w['pistons']:
        for r in q['roles']:
            for _, by in r['carry']:
                for s in by:
                    if home(s) != home(q['victim']): links[home(s)].add(home(q['victim'])); links[home(q['victim'])].add(home(s))
    # `world` numbers the segments, `timing` may do it in another order: count the weight here
    p = subprocess.run([exe, 'pistons', f], capture_output=True, text=True).stdout; loads = {int(s): int(l) for s, l in re.findall(r'^segment (\d+): load (\d+)', p, re.M)}
    heavy = {home(s) for s, l in loads.items() if l > pl}
    pairs = {tuple(sorted((a, b))) for a in heavy for b in links[a] if heavy <= {a, b}}
    print(os.path.basename(f), 'heavy', sorted(heavy), 'of', len({home(s) for s in range(n)}), 'kinds:', len(pairs), 'pairs', flush=True); jobs += [(f, p) for p in sorted(pairs)]
def ask(job):
    f, (a, b) = job; t = time.time(); said = subprocess.run([sys.executable, root + '/tools/exact_layout.py', f, '--free', f'{a},{b}', '--near', str(near), '--shift', str(near), '--pl', str(pl), '--hard', '--time', str(seconds), '--jobs', '3', '--out', f'{os.path.splitext(f)[0]}_{a}_{b}_{pl}.flyer' if 'scratchpad' in f else os.path.join(os.environ.get('TEMP', '.'), f'{os.path.basename(f)[:-6]}_{a}_{b}_{pl}.flyer')], capture_output=True, text=True).stdout
    return os.path.basename(f), (a, b), 'none' if 'INFEASIBLE' in said else 'FOUND ' + said[-300:] if 'DONE' in said else '?', f'{time.time() - t:.0f} s'
with ThreadPoolExecutor(parallel) as pool:
    for got in pool.map(ask, jobs): print(*got, flush=True)
