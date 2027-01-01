"""The user's idea: two equal chains, each with all its pistons in a chunk of its own, going up. The back T is pulled by a pair: each of its stickies rides on the other chain. chains.py PL SECONDS JOBS BOX [glue choices]
Per side a segment F (that moves at tick 0, when the pair races) and a segment G in front of it, 2.5 bps: every timing."""
import sys, subprocess, time, itertools
from concurrent.futures import ThreadPoolExecutor, as_completed
pl, seconds, jobs, box = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; glue = sys.argv[5] if len(sys.argv) > 5 else '0,1,6,7,8,9,14,15'
word = lambda w: ''.join('m' if t in w else '.' for t in range(8)); even = list(itertools.combinations(range(0, 8, 2), 2)); pair = 'L:pull:0:4+0 R:pull:0:4+1'
def one(t, f, g):
    out = f'out/chain_{pl}_{word(t)}_{word(f)}_{word(g)}.json'
    r = subprocess.run([sys.executable, 'fit.py', out, '8', pl, seconds, '2', box, 'F2:' + word(f), 'G2:' + word(g), 'T:' + word(t), '--most', '3', '--no-chance', '--up', '--team', pair, '--need', 'team', '--glue', glue], capture_output=True, text=True); return word(t), word(f), word(g), r.stdout, r.stderr[-200:]
todo = [(t, f, g) for t in ((2, 4), (2, 6)) for f in ((0, 2), (0, 4), (0, 6)) for g in even]; began = time.time(); no = 0
with ThreadPoolExecutor(jobs) as pool:
    for x in as_completed([pool.submit(one, *a) for a in todo]):
        t, f, g, said, wrong = x.result(); n, u = said.count('INFEASIBLE'), said.count('UNKNOWN'); found = 'OPTIMAL' in said or said.count('FEASIBLE') > n; no += not found and not u
        if found or u or wrong: print(f'{time.time() - began:.0f} s T {t} F {f} G {g}:', 'FOUND' if found else f'{n} no, {u} open', wrong, flush=True)
print('impossible', no, 'of', len(todo), f'{time.time() - began:.0f} s')
