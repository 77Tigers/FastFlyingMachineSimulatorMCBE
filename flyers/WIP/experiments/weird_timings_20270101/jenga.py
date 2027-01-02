"""Jenga: two segments side by side push two segments, which push two segments. Each gives half of the pushes of both in front.
jenga.py OUT.jsonl EXE WORD STEP DELAY LONG STEPS SEEDS KIND   KIND: jenga (A and B each push both), plain (two chains, each pushes its own), weave (A and B swap at every layer)
Layer k begins STEP ticks before the one behind it, B always DELAY ticks after A. The first and last two layers are moved from outside."""
import json, os, re, subprocess, sys
out, exe, word, step, delay, long, steps, seeds, kind = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3], *map(int, sys.argv[4:9]), sys.argv[9]
turn = lambda d: word[-d % len(word):] + word[:-d % len(word)]
moves = len(re.findall('1', word))
words, arrows, given = [], [], []
for k in range(long):
    for b in (0, 1):
        v = 2 * k + b; words.append(turn(b * delay - step * k))
        if k < 2 or k >= long - 2: given.append(v); continue
        back = [2 * k - 2, 2 * k - 1]
        arrows += {'jenga': [f'arrow {v} push {s} {moves // 2}' for s in back], 'plain': [f'arrow {v} push {back[b]} {moves}'], 'weave': [f'arrow {v} push {back[1 - b]} {moves}']}[kind]
text = ''.join(f'word {w}\n' for w in words) + '\n'.join(arrows) + '\n' + ''.join(f'given {g}\n' for g in given) + 'without rod stone terracotta\n'
why = ''; pls = None
try:
    p = subprocess.run([exe, 'build', '--steps', str(steps), '--builders', '1', '--seeds', str(seeds)], input=text, capture_output=True, text=True, timeout=float(os.environ.get('CAP', 170)))
    m = re.search(r'\[([\d, ]+)\] \d+ ms each', p.stdout); pls = sorted(int(x) for x in m[1].split(',')) if m else []
    if not pls: why = (p.stdout + p.stderr).strip()[-140:]
except subprocess.TimeoutExpired: why = 'too long'
open(out, 'a').write(json.dumps(dict(kind=kind, word=word, step=step, delay=delay, long=long, steps=steps, pls=pls, why=why)) + '\n')
print(word, kind, 'step', step, 'delay', delay, 'long', long, pls, why, flush=True)
