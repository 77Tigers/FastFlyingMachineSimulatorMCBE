"""Asks the exact solver about many flyers: can one of the logs get to a push limit, if its too heavy segments and those around them may all change? ask_all.py EXE PL MOST NEAR TIME MINUTES JOBS OUT LOG..
Takes the flyers with at most MOST blocks above PL, the fewest first, only the lightest three of each graph. Free are the too heavy segments and their partners. OUT is a log: FLYER|ANSWER|SECONDS; what is found is OUT.NAME.flyer."""
import collections, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(os.path.join(here, *['..'] * 4)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
exe = os.path.abspath(sys.argv[1]); pl, most, near, seconds = map(int, sys.argv[2:6]); end = time.time() + 60 * float(sys.argv[6]); jobs = int(sys.argv[7]); out = sys.argv[8]; done = {l.split('|')[0] for l in open(out)} if os.path.exists(out) else set(); found = []
for log in sys.argv[9:]:
    for r in screen.rows_of(log):
        over = sum(max(0, l - pl) for l in r['loads'] or [99]); f = os.path.join(os.path.dirname(log), 'long' if 'long' in os.path.basename(log) else 'flyers', r['flyer'] or '-')
        if 0 < over <= most and os.path.exists(f): found.append((over, sum(l == pl for l in r['loads']), f.replace('\\', '/'), r['text']))
each = collections.Counter(); todo = []
for over, _, f, t in sorted(found):
    each[t] += 1
    if each[t] <= 3 and f not in done: todo.append((over, f))
def one(job):
    over, f = job
    if time.time() > end: return
    words, arrows = screen.read(exe, f); loads = [int(x) for x in re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout)[1].split(',')]; heavy = {s for s, l in enumerate(loads) if l > pl}; free = set(heavy)
    for v, _, s in arrows:
        if v in heavy or s in heavy: free |= {v, s}
    free = {s for s in free if s < len(words)}; new = f"{out}.{os.path.basename(os.path.dirname(os.path.dirname(f)))}_{os.path.basename(f)}"; began = time.time()
    said = subprocess.run([sys.executable, os.path.join(root, 'tools', 'exact_layout.py'), os.path.abspath(f), '--free', ','.join(map(str, sorted(free))), '--near', str(near), '--pl', str(pl), '--hard', '--part', '--lazy', '--exe', exe, '--jobs', '2', '--time', str(seconds), '--out', os.path.abspath(new)], capture_output=True, text=True, cwd=root)
    m = re.findall(r'INFEASIBLE|UNKNOWN|FEASIBLE|OPTIMAL', said.stdout); answer = m[-1] if m else 'ERROR'; open(out, 'a').write(f'{f}|{answer}|{time.time() - began:.0f}\n')
    if answer not in ('INFEASIBLE', 'UNKNOWN'): print(over, f, answer, (said.stdout + said.stderr)[-300:], flush=True)
    return answer
with ThreadPoolExecutor(jobs) as pool: print(len(todo), 'flyers:', dict(collections.Counter(pool.map(one, todo))))
