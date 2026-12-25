"""The exact solver asked about many sets of free segments, one after the other: ask.py LOG SECONDS JOBS TIME PL NEAR SHIFT FLYER SET..   (SET 3,4,5, or +2: every set of 2 more segments beside those above PL). Goes on where LOG stopped; a layout goes to LOG.SET.flyer."""
import sys, subprocess, time, itertools, bank, os, re
from concurrent.futures import ThreadPoolExecutor
log, seconds, jobs, t, pl, near, shift, f, *sets = sys.argv[1:]; end = time.time() + float(seconds); w, a, l = bank.graph(f); hot = [i for i, x in enumerate(l) if x > int(pl)]; todo = []
touch = {i: {s for v, _, s, _ in a if v == i} | {v for v, _, s, _ in a if s == i} for i in range(len(w))}
for s in sets:
    if s[0] != '+': todo.append(s); continue
    for e in itertools.combinations([i for i in range(len(w)) if i not in hot], int(s[1:])):
        have = set(hot[:1]); rest = set(hot[1:]) | set(e)
        while any(touch[i] & have for i in rest): i = next(i for i in rest if touch[i] & have); have.add(i); rest.discard(i)
        if not rest: todo.append(','.join(map(str, sorted(have))))
tag = lambda s: f'{os.path.basename(f)[:-6]} {s} pl{pl} n{near} s{shift}'; old = open(log).read() if os.path.exists(log) else ''; todo = [s for s in todo if tag(s) + ':' not in old]
def one(s):
    if time.time() + float(t) / 2 > end: return
    r = subprocess.run([sys.executable, '../../../../tools/exact_layout.py', f, '--free', s, '--near', near, '--shift', shift, '--pl', pl, '--hard', '--part', '--jobs', '2', '--time', t, '--out', f"{log}.{s.replace(',', '_')}.flyer"], capture_output=True, text=True).stdout
    m = re.search(r'(\d+) s: free.*?(INFEASIBLE|UNKNOWN|FEASIBLE|OPTIMAL)', r); m = m and (m[2], m[1]) or ('?', r[-200:]); open(log, 'a').write(f'{tag(s)}: {m[0]} {m[1]}\n')
    if 'FEAS' in m[0] and m[0] != 'INFEASIBLE' or m[0] in ('OPTIMAL', '?'): print(tag(s), m, flush=True)
with ThreadPoolExecutor(int(jobs)) as ex: list(ex.map(one, todo))
t = [x for x in open(log) if x.startswith(os.path.basename(f)[:-6] + ' ')]; print(len(todo), 'asked now or left;', {k: sum(f': {k}' in x for x in t) for k in ('INFEASIBLE', 'UNKNOWN', 'FEASIBLE', 'OPTIMAL')})
