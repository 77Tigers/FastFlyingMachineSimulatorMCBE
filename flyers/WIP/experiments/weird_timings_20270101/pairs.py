"""Do chains get lighter side by side? One endless piece of a chain, and two of them, the second DELAY ticks later: pairs.py OUT.jsonl EXE WORD PUSHES PULLS LONG STEPS SEEDS JOBS DELAY..     (DELAY "-": one chain alone)
Every segment is pushed PUSHES times by the one behind it, which begins 4 ticks later or earlier as in the chain of records, and pulled PULLS times by the one in front. The two at each end are moved from outside. Nothing ties the two chains together: they may only share power."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
STEP = int(os.environ.get("STEP", 4)); out, exe, word, pushes, pulls, long, steps, seeds, jobs = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3], *map(int, sys.argv[4:10])
turn = lambda d: word[-d % len(word):] + word[:-d % len(word)]
def go(delay):
    words, arrows, given = [], [], []
    for b in ([0] if delay == '-' else [0, int(delay)]):
        at = len(words); words += [turn(b - STEP * k) for k in range(long)]; given += [at, at + 1, at + long - 2, at + long - 1]
        for v in range(at + 2, at + long - 2): arrows += [f'arrow {v} push {v - 1} {pushes}'] * (pushes > 0) + [f'arrow {v} pull {v + 1} {pulls}'] * (pulls > 0)
    text = ''.join(f'word {w}\n' for w in words) + '\n'.join(arrows) + '\n' + ''.join(f'given {g}\n' for g in given) + 'without rod stone terracotta\n'
    try: p = subprocess.run([exe, 'build', '--steps', str(steps), '--builders', '1', '--seeds', str(seeds), '--seed', os.environ.get('SEED', '1')], input=text, capture_output=True, text=True, timeout=float(os.environ.get("CAP", 100)))
    except subprocess.TimeoutExpired: return delay, None, 'too long'
    m = re.search(r'\[([\d, ]+)\] \d+ ms each', p.stdout); pls = [int(x) for x in m[1].split(',')] if m else []
    open(out, 'a').write(json.dumps(dict(word=word, pushes=pushes, pulls=pulls, long=long, steps=steps, delay=delay, pls=pls)) + '\n'); return delay, pls, '' if pls else (p.stdout + p.stderr).strip()[-140:]
with ThreadPoolExecutor(jobs) as pool:
    for d, pls, why in pool.map(go, sys.argv[10:]): print('delay', d, sorted(pls or []), why, flush=True)
