"""Where is the shape of the first layout lost? shape_lost.py EXE FATE.jsonl    (EXE prints SHAPE: of the layout that was chosen, and after the hops; and BLOCKS after round 1)"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from choices import drawn_out, flyer, handed
exe, tmp, texts = os.path.abspath(sys.argv[1]), tempfile.mkdtemp(), list(dict.fromkeys(r['text'] for r in t.graphs.rows_of(sys.argv[2])))
for i, x in enumerate(texts):
    with open(f'{tmp}/{i}.t', 'w') as f: f.write(x)
def one(job):
    way, i, seed = job; rank = (seed - 1) % 8 if seed <= 8 else 7 - (seed - 1) % 8
    said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(12000 * texts[i].count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'AT': '1', 'ONLY': '1', 'AIM': way, 'RANK': str(rank)}).stderr.splitlines()
    shapes = [list(map(float, x.split()[3:])) for x in said if x.startswith(f'SHAPE {way}')]; blocks = next((json.loads(x[7:]) for x in said if x.startswith('BLOCKS')), None)
    return way, i, rank, shapes, blocks and dict(drawn=drawn_out, handed=handed)[way](flyer(dict(now=blocks, text=texts[i]), 'now'))
with ThreadPoolExecutor(4) as pool: got = list(pool.map(one, [(w, i, s) for w in ('drawn', 'handed') for i in range(len(texts)) for s in range(1, 17)]))
def level(v, g): v, g = np.array(v, float), np.array(g); return np.concatenate([[0]]) if len(v) == 0 else np.array([(x - v[g == k].mean()) / (v[g == k].std() + 1e-9) for x, k in zip(v, g)])
for way in ('drawn', 'handed'):
    each = [(i, rank, a, b) for w, i, rank, s, _ in got if w == way for a, b in s]; i, rank, a, b = zip(*each); c = lambda x, y, g: np.mean(level(x, g) * level(y, g))
    print(f'{way}: {len(each)} layouts: rank with the chosen layout {c(rank, a, i):+.2f}, chosen layout with that after the hops {c(a, b, i):+.2f}, rank with that {c(rank, b, i):+.2f}')
    i, rank, z = zip(*[(i, rank, z) for w, i, rank, _, z in got if w == way and z is not None]); print(f'   rank with the flyer after round 1: {c(rank, z, i):+.2f} ({len(z)} flyers, luck {len(z) ** -.5:.2f})')
