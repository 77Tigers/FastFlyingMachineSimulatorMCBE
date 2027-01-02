"""Tries numbers for the estimate: knobs.py EXE OUT SECONDS [START]   EXE takes them from KNOBS (out/env.py). Every try asks for all graphs of the fitted timings and of the older builds anew, as the numbers also decide which pistons it takes. Goal: rank correlation over both halves, minus a part of the error of the PL."""
import json, os, random, statistics as st, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import judge, graphs
THREADS = int(os.environ.get('THREADS', 4)); rows = list(judge.read(['out/first.jsonl', 'out/old.jsonl'])); more = {}
for held in (False,):
    for r, y in judge.read(['out/again/log.jsonl']): more.setdefault(r['text'], []).append((y, max(r['loads'])))
rows = [(dict(r, loads=[st.mean([max(r['loads'])] + [x[1] for x in more.get(r['text'], [])])]), st.mean([y] + [x[0] for x in more.get(r['text'], [])])) for r, y in rows]  # the middle of two builds where there are two
names = sorted({r['name'] for r, _ in rows}); G = [graphs.parse(r['text']) for r, _ in rows]
TEXT = ['\n'.join([f"graph {len(g[0])} {g[0][0].count('1')} {len(g[0][0])}", *[l for l in r['text'].splitlines() if l.startswith('arrow')], 'words ' + ' '.join(g[0]), 'end']) + '\n' for (r, _), g in zip(rows, G)]
def ask(exe, knobs):
    def part(i): return subprocess.run([exe, 'estimate', '--many'], input=''.join(TEXT[i::THREADS]), capture_output=True, text=True, env=dict(os.environ, KNOBS=','.join(map(str, knobs)))).stdout.splitlines()
    with ThreadPoolExecutor(THREADS) as pool: out = list(pool.map(part, range(THREADS)))
    return [judge.burden(json.loads(out[i % THREADS][i // THREADS])) for i in range(len(TEXT))]
def score(e):
    R = {}
    for (r, y), b in zip(rows, e):
        if b is not None: R.setdefault(r['name'], []).append((b, y, max(r['loads'])))
    c = {n: st.correlation(judge.ranks([x[0] for x in R[n]]), judge.ranks([x[1] for x in R[n]])) for n in names}; off = {n: [x[2] - x[0] for x in R[n]] for n in names}; mid = st.median(st.median(v) for v in off.values())
    rms = np.mean([np.sqrt(np.mean([(x - mid) ** 2 for x in v])) for v in off.values()]); new, old = (np.mean([c[n] for n in names if (n[0] in 'Nm') == k]) for k in (True, False)); return new, old, rms, mid, c
def line(k, s): return f'{",".join(f"{x:g}" for x in k)}  new {s[0]:.3f} old {s[1]:.3f} rms {s[2]:.2f} mid {s[3]:+.2f}'
if __name__ == '__main__':
    exe = os.path.abspath(sys.argv[1]); log = open(sys.argv[2], 'a')
    if sys.argv[3] == 'climb':  # climb SECONDS START STEP: changes one or two numbers at a time and keeps what is better
        end = time.time() + float(sys.argv[4]); best = [float(x) for x in sys.argv[5].split(',')]; step = [float(x) for x in sys.argv[6].split(',')]; rng = random.Random(1); value = lambda s: s[0] + s[1] - .1 * s[2]; now = score(ask(exe, best)); print(line(best, now), flush=True); moves = [i for i, x in enumerate(step) if x]; seen = {tuple(best)}
        while time.time() < end:
            new = list(best)
            for i in rng.sample(moves, rng.choice((1, 1, 2))): new[i] = round(new[i] + rng.choice((-1, 1)) * step[i] * rng.choice((.5, 1, 2)), 3)
            if tuple(new) in seen: continue
            seen.add(tuple(new)); s = score(ask(exe, new)); print(line(new, s), '  better' if value(s) > value(now) else '', file=log, flush=True)
            if value(s) > value(now): best, now = new, s; print(line(best, now), flush=True)
        sys.exit()
    for k in sys.argv[3:]:
        knobs = [float(x) for x in k.split(',')]; t = time.time(); s = score(ask(exe, knobs)); l = line(knobs, s); log.write(l + '\n'); log.flush(); print(l, f'{time.time() - t:.0f} s', ' '.join(f'{x:.2f}' for x in s[4].values()), flush=True)
