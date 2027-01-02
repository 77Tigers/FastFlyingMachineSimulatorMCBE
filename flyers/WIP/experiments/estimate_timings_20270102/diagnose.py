"""What built flyers consist of, next to what the estimate says: diagnose.py EXE LOG..   Only the timings for fitting. Per timing, for a segment: glue, power blocks (redstone, observers) and pistons, built and estimated, and pistons per power block. For people to look at."""
import collections, os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import judge
exe = os.path.abspath(sys.argv[1]); rows = [(f, r, y) for f in sys.argv[2:] for r, y in judge.read([f])]; known = judge.said(exe, [(r, y) for _, r, y in rows])
def one(x):
    f, r, _ = x; out = subprocess.run([exe, 'pistons', f'{os.path.dirname(f)}/flyers/{r["seed"]}.flyer'], capture_output=True, text=True).stdout
    return r, known[r['text']], [tuple(map(int, m)) for m in re.findall(r'segment \d+: load \d+ = (\d+) glue \+ (\d+) power \+ (\d+) pistons', out)]
with ThreadPoolExecutor(6) as pool: all_ = list(pool.map(one, rows))
by = collections.defaultdict(list)
for r, s, built in all_:
    if judge.burden(s) is not None and len(built) == r['size']: by[r['name']].append((r, s, built))
print(f"{'timing':10}   n   glue: built said  power: built said  pistons: built said  moves per power block: built said")
for name, l in sorted(by.items()):
    col = lambda k: st.mean(b[k] for _, _, built in l for b in built); say = lambda f: st.mean(f(p) for _, s, _ in l for p in s['parts']); m = l[0][0]['moves']
    print(f"{name:10} {len(l):3}   {col(0):11.2f} {say(lambda p: p['glue']):5.2f}  {col(1):11.2f} {say(lambda p: p['redstone'] + p['power']):5.2f}  {col(2):12.2f} {say(lambda p: p['pistons']):5.2f}  {m / col(1):20.2f} {m / say(lambda p: p['redstone'] + p['power']):5.2f}")
