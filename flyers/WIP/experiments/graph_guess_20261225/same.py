"""`explore --same` on the best flyers of a log of share.py, each once: same.py OUT SECONDS EACH NUMBER   (JOBS=5; ALL=1: also those that do not share; LOW and HIGH as in share.py). Results are added to the log with how="same", so they can be polished again."""
import sys, os, json, time, random, subprocess
out, seconds, each, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); sys.argv[3] = next(iter(sys.argv[5:]), 'best/ten_segments_only_the_arm_at_17.flyer')
import share, hunt, bank, profiles
from concurrent.futures import ThreadPoolExecutor
end = time.time() + seconds; up = {r['file']: r['parent'] for r in share.R}
def root(f):
    while up.get(f): f = up[f]
    return f
seen = {root(r['parent']) for r in share.R if r.get('how') == 'same'}; todo = []  # only one of those that come from the same build from nothing
for r in sorted((r for r in share.R if r.get('how') != 'same' and (share.shares(r) or os.environ.get('ALL'))), key=share.bad):
    if root(r['file']) not in seen: seen.add(root(r['file'])); todo.append(r)
if os.environ.get('GOOD'):  # GOOD=13: only those whose arm could weigh so little alone (screen.py)
    good = {r['key'] for r in map(json.loads, open('out/screen.jsonl')) if r['load'] <= int(os.environ['GOOD']) and r['is'] == 'yes'}; keys = json.load(open('out/keys.json')); todo = [r for r in todo if r['file'] in keys and keys[r['file']][2] in good]
print(len(todo), 'left', flush=True)
def one(r):
    if time.time() + each > end + 5: return
    p = f"{out}/{int(time.time() * 100)}{random.randrange(100)}s.flyer"; subprocess.run([hunt.exe, 'explore', r['file'], str(each), str(random.randrange(10 ** 6)), p, '--same'], capture_output=True)
    if not os.path.exists(p): p = r['file']
    l, e = profiles.profile(p); w, a, _ = bank.graph(p); q = dict(file=p, parent=r['file'], rung=9, how='same', loads=l, reach=[[*x, y] for x, y in sorted(e.items())], w=w, a=a); c = share.canon(q)
    with share.lock: open(share.log, 'a').write(json.dumps(q) + '\n')
    over = lambda l: sum(max(0, x - 14) for x in l); print(over(r['loads']), r['loads'], '>', over(l), l, sum(l), c and ([l[i] for i in c[:3]], c[3:]), p.split('/')[-1], flush=True)
with ThreadPoolExecutor(int(os.environ.get('JOBS', 5))) as ex: list(ex.map(one, todo[:n]))
