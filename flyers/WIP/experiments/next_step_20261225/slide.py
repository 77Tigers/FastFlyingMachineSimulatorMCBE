"""Which squeezer moves a flyer how much? slide.py EXE FATE.jsonl SEEDS    (EXE prints SLIDE: per round and squeezer how often it was tried, what became of that, how many pistons moved, and the squares of the changes in weight)"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, tmp, texts = os.path.abspath(sys.argv[1]), tempfile.mkdtemp(), list(dict.fromkeys(r['text'] for r in graphs.rows_of(sys.argv[2])))
for i, x in enumerate(texts):
    with open(f'{tmp}/{i}.t', 'w') as f: f.write(x)
def one(job):
    i, seed = job; got = np.zeros((8, 4, 7))
    for x in subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(12000 * texts[i].count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3'}).stderr.splitlines():
        if x.startswith('SLIDE'): _, r, k, v = x.split(' ', 3); got[int(r), int(k)] += json.loads(v)
    return got
with ThreadPoolExecutor(4) as pool: got = sum(pool.map(one, [(i, s) for i in range(len(texts)) for s in range(1, int(sys.argv[3]) + 1)]))
# In round 1 the flyer is loose, and glue is only an estimate: not counted.
print('rounds  squeezer   tries   taken  changed  pistons moved  weight change  | share of placements, of moved pistons, of all sliding')
for name, r in (('2-3', [1, 2]), ('4-6', [3, 4, 5]), ('7-8', [6, 7])):
    s = got[r].sum(0)
    for k, what in enumerate(("replace", "share", "glue", "move")):
        n, taken, changed, moved, square, steps, _ = s[k]
        print(f'{name:6}  {what:8} {n:8.0f} {taken / n:7.0%} {changed / n:7.0%} {moved / max(changed, 1):10.1f} {(square / max(changed, 1)) ** .5:14.3f}        | {steps / s[:, 5].sum():5.0%} {moved / s[:, 3].sum():5.0%} {square / s[:, 4].sum():5.0%}')
    print(f'        all: slides {s[:, 4].sum() / s[:, 5].sum() * 1000:.2f} per 1000 placements')
