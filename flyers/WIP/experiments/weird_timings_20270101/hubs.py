"""Chains side by side, with and without points for power blocks (test builder with HUBS, WHOLE): hubs.py EXE OUT.jsonl JOBS STEPS FIRST LAST WORD,STEP,PUSHES,PULLS,LONG,DELAY[,DELAY].. -- WAY.."""
import json, os, re, statistics as st, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import next_step
exe, out, jobs, steps, first, last = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:7]); cut = sys.argv.index('--'); cases, ways = sys.argv[7:cut], sys.argv[cut + 1:]
def text(case):
    word, step, pushes, pulls, long, *delays = case.split(','); step, pushes, pulls, long = map(int, (step, pushes, pulls, long)); c = len(word); W, A, G = [], [], []; turn = lambda d: word[-d % c:] + word[:-d % c]
    for b in map(int, delays):
        at = len(W); W += [turn(b - step * k) for k in range(long)]; G += [at, at + 1, at + long - 2, at + long - 1]
        for v in range(at + 2, at + long - 2): A += [f'arrow {v} push {v - 1} {pushes}'] * (pushes > 0) + [f'arrow {v} pull {v + 1} {pulls}'] * (pulls > 0)
    return '\n'.join([f'word {w}' for w in W] + A + [f'given {g}' for g in G] + ['without rod stone terracotta', ''])
def go(job):
    case, way, seed = job; env = dict(os.environ, **dict(x.split('=') for x in way.split(',') if '=' in x))
    try: said = subprocess.run([exe, 'build', '--steps', str(steps), '--builders', '1', '--seed', str(seed)], input=text(case), capture_output=True, text=True, env=env, timeout=float(os.environ.get("CAP", 900))).stdout
    except subprocess.TimeoutExpired: said = ''
    m = re.search(r'loads \[(.*?)\]', said); loads = [int(x) for x in m[1].split(',')] if m else None
    open(out, 'a').write(json.dumps(dict(case=case, way=way, seed=seed, steps=steps, loads=loads)) + '\n'); return float(next_step.level(loads)) if loads else 99
# A build of a piece with an even half of its seed only looks for chains that are alike all along, which two chains seldom are.
todo = [(c, w, s) for s in range(first, last + 1) if first == last or s // 2 % 2 for c in cases for w in ways]
with ThreadPoolExecutor(jobs) as pool: got = dict(zip(todo, pool.map(go, todo)))
for c in cases:
    for w in ways: l = sorted(got[j] for j in todo if j[:2] == (c, w)); print(f'{c} {w:16} lightest {l[0]:.2f} middle {st.median(l):.2f} |', *(f'{x:.2f}' for x in l), flush=True)
