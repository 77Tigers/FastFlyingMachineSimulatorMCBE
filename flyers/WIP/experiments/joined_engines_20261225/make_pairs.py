"""Flyers before and after polishing, for any timings: make_pairs.py EXE OUT.jsonl MINUTES STEPS SECONDS SEEDS TIMING..   (TIMING: a file for `graph-construct build --timing`, or a flyer)
Every timing is built SEEDS times with STEPS steps, and each flyer polished SECONDS with `explore --same`. For closeness.py. Goes on where OUT stopped."""
import json, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
exe, out = os.path.abspath(sys.argv[1]), sys.argv[2]; minutes, steps, seconds, seeds = float(sys.argv[3]), *sys.argv[4:6], int(sys.argv[6]); end = time.time() + 60 * minutes
done = {(r['how'], r['seed']) for r in map(json.loads, open(out))} if os.path.exists(out) else set()
run = lambda *a: subprocess.run([exe, *map(str, a)], capture_output=True, text=True).stdout; loads = lambda s: (lambda m: [int(x) for x in m[-1].split(',')] if m else None)(re.findall(r'loads \[(.*?)\]', s))
def one(job):
    name, text, seed = job
    if time.time() > end or (name, seed) in done: return
    with tempfile.TemporaryDirectory() as d:
        open(d + '/t', 'w').write(text); a = run('build', '--timing', d + '/t', '--steps', steps, '--seed', seed, '-o', d + '/a.flyer')
        if '(0 problems)' not in a: return
        b = loads(run('explore', d + '/a.flyer', seconds, seed, d + '/b.flyer', '--same'))
        if b: open(out, 'a').write(json.dumps(dict(how=name, seed=seed, before=loads(a), after=b)) + '\n')
jobs = []
for f in sys.argv[7:]:
    t = run('timing', f).split('\n', 1)[1] if f.endswith('.flyer') else open(f).read(); w = re.findall(r'^word (\d+)', t, re.M); name = f"{os.path.basename(f).rsplit('.', 1)[0]} {10 * w[0].count('1') / len(w[0]):.2f} bps"; jobs.append((name, t))
with ThreadPoolExecutor(3) as pool: list(pool.map(one, [(n, t, s) for s in range(1, seeds + 1) for n, t in jobs]))
