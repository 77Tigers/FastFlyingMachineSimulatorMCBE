"""A search of its own from the lightest graph of each kind of back (classes.way), so that the best one does not get all the time: apart.py EXE M/C OUT MINUTES JOBS AT_ONCE FIRST LAST LOG..
MINUTES for each, JOBS for each, AT_ONCE of them side by side; from the FIRST to the LAST lightest kind. Where a build kept its flyer the search goes on from the blocks too."""
import collections, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../../..')); sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(HERE, '../weird_20261228')]
import classes, graphs, next_step
exe, speed, out, minutes, jobs, at_once, first, last = sys.argv[1:9]; best = {}; m, c = map(int, speed.split('/'))
for log in sys.argv[9:]:
    for r in graphs.rows_of(log):
        if not r.get('loads') or not r.get('text') or r.get('up'): continue
        g = graphs.parse(r['text'])
        if (g[0][0].count('1'), len(g[0][0])) != (m, c): continue
        way, level = classes.way(*g), float(next_step.level(r['loads'])); file = r.get('flyer') and os.path.join(os.path.dirname(log), 'flyers', os.path.basename(r['flyer']))
        if way not in best or level < best[way][0]: best[way] = level, r, file if file and os.path.exists(file) else None
kinds = sorted(best.items(), key=lambda b: b[1][0])[int(first):int(last)]; os.makedirs(out, exist_ok=True); print(len(best), 'kinds', flush=True)
def go(job):
    i, (way, (level, row, file)) = job; name = f'{out}/{i}'; start = file or name + '_start.jsonl'
    if not file: open(start, 'w').write(json.dumps({**row, 'flyer': None}) + '\n')
    with open(name + '.txt', 'w') as said: subprocess.run([sys.executable, os.path.join(ROOT, 'tools/breed.py'), exe, name, minutes, jobs, start, '--speed', speed, '--usual', '11', '--seed', str(i + 1)], stdout=said, stderr=said)
    now = [l for l in open(name + '.txt') if ' left: ' in l]; print(i, way, f'{level:.2f} ->', now[-1][:150].strip() if now else 'nothing lighter', flush=True)
with ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(go, enumerate(kinds, int(first))))
