"""Asks the exact solver to bring the too heavy segments of a flyer down, with a few others free at a time: solve.py EXE FLYER LOG MINUTES [--pl 14] [--more 2] [--near 1] [--time 45] [--jobs 2] [--flows]
The small sets first (see sets.py), none that is in LOG already, unless the last answer was UNKNOWN and there is more --time now. A layout that is found goes to LOG.SET.flyer. INFEASIBLE holds within the cells that --near allows only."""
import argparse, collections, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
arg = argparse.ArgumentParser(); add = arg.add_argument; [add(n) for n in ('exe', 'flyer', 'log')]; add('minutes', type=float); add('--pl', default='14'); add('--more', default='2'); add('--near', default='1'); add('--time', type=int, default=45); add('--jobs', type=int, default=2); add('--flows', action='store_true', help='the old way to keep segments in one piece'); o = arg.parse_args()
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(os.path.join(here, *['..'] * 4)); end = time.time() + 60 * o.minutes; known = {}
sets = subprocess.run([sys.executable, os.path.join(here, 'sets.py'), o.exe, o.flyer, o.pl, o.more], capture_output=True, text=True, check=True).stdout.split(); name = os.path.basename(o.flyer)[:-6]
tag = lambda s: f'{name} {s} pl{o.pl} near{o.near}'
if os.path.exists(o.log):
    for l in open(o.log): k, answer, t = l.rstrip('\n').rsplit('|', 2); known[k] = (answer, int(t))
def one(s):
    if time.time() > end or tag(s) in known and (known[tag(s)][0] != 'UNKNOWN' or known[tag(s)][1] >= o.time): return
    out = f"{o.log}.{s.replace(',', '_')}.flyer"
    said = subprocess.run([sys.executable, os.path.join(root, 'tools', 'exact_layout.py'), os.path.abspath(o.flyer), '--free', s, '--near', o.near, '--pl', o.pl, '--hard', '--part', *([] if o.flows else ['--lazy']), '--exe', os.path.abspath(o.exe), '--jobs', '2', '--time', str(o.time), '--out', os.path.abspath(out)], capture_output=True, text=True, cwd=root)
    m = re.findall(r'INFEASIBLE|UNKNOWN|FEASIBLE|OPTIMAL', said.stdout); answer = m[-1] if m else 'ERROR'; known[tag(s)] = (answer, o.time); open(o.log, 'a').write(f'{tag(s)}|{answer}|{o.time}\n')
    if answer not in ('INFEASIBLE', 'UNKNOWN'): print(s, answer, (said.stdout + said.stderr)[-400:], flush=True)
with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(one, sets))
print(len(sets), 'sets:', dict(collections.Counter(known[tag(s)][0] if tag(s) in known else 'not asked' for s in sets)))
