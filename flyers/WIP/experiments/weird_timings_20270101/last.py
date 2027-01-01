"""The back of a flyer in its smallest form: segment 0 can only be pulled (by helpers that are moved from outside, two for every start time) and has to push segment 1, all moves. usage: python last.py STEPS WORD.. (or N for the plain rhythm with N moves)
Second number: the same, but segment 1 only needs so much from segment 0 that one move less, two less.. are left to helpers."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
EXE = os.path.abspath(os.environ.get('EXE') or '../../../../target/release/graph-construct.exe')
def turn(w, d): d %= len(w); return w[-d:] + w[:-d] if d else w
def go(job):
    w, k = job; c, m = len(w), w.count('1'); step = 1 + (c % 2 == 0)
    words = [w, turn(w, -4)] + [turn(w, d) for _ in range(2) for d in range(0, c, step)]; helpers = range(2, len(words))
    # The moves of segment 1: k by segment 0, and the others by helpers in front of it that pull.
    text = ''.join(f'word {x}\n' for x in words) + ''.join(f'arrow 0 pull {s}\n' for s in helpers if words[s] != words[0])
    dots = ''
    if k: text += f'arrow 1 push 0 {k}\n'
    if k < m: dots = 'dot ' + ' '.join(str(s) for s in helpers if words[s] != words[1]) + '\n'; text += f'arrow 1 pull {len(words)} {m - k}\n'
    text = text.replace('arrow 0', dots + 'arrow 0', 1) + ''.join(f'given {s}\n' for s in helpers) + f"without {os.environ.get('WITHOUT', 'rod stone terracotta')}\n"
    if 'KEEP' in os.environ: open(os.environ['KEEP'] + f'_{k}.t', 'w').write(text)
    p = subprocess.run([EXE, 'build', '--steps', sys.argv[1], '--builders', '1', '--seeds', '3'], input=text, capture_output=True, text=True); r = re.search(r'\[([\d, ]+)\] \d+ ms each', p.stdout)
    pls = [int(x) for x in r[1].split(',')] if r else []
    if 'OUT' in os.environ: open(os.environ['OUT'], 'a').write(json.dumps(dict(word=w, moves=m, cycle=c, pushes=k, pls=pls, pl=min(pls, default=None), steps=int(sys.argv[1]), without=os.environ.get('WITHOUT', 'rod stone terracotta'))) + '\n')
    return f'{m}/{c} {w}', k, pls or (p.stdout + p.stderr)[-120:]
jobs = [(w, k) for a in sys.argv[2:] for w in ['10' * int(a) + '0000' if len(a) < 3 else a] for k in range(w.count('1'), max(-1, w.count('1') - int(os.environ.get('LESS', 3))), -1)]
with ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as pool:
    for m, k, said in pool.map(go, jobs): print(f'{m}, the last one pushes {k}: {said}', flush=True)
