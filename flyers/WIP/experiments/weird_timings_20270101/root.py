"""How light can the last segment of a flyer be? It can only be pulled. All start times are there twice, moved from outside, and any of them may pull it. usage: python root.py OUT.jsonl STEPS SEEDS JOBS [COUNT] < words
COUNT: so many segments of which each can only be pulled from outside, but may do anything for each other (they begin at start times that the search chooses at random: one line per try)."""
import json, os, random, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.environ.get('EXE') or os.path.join(HERE, '../../../../target/release/graph-construct.exe'); WITHOUT = os.environ.get('WITHOUT', 'rod stone terracotta')
def turn(word, d): d %= len(word); return word[-d:] + word[:-d] if d else word
def build(job):
    word, lags = job; c = len(word); step = 2 if c % 2 == 0 else 1; n = len(lags); words = [turn(word, d) for d in lags] + [turn(word, d) for _ in range(2) for d in range(0, c, step)]
    t = ''.join(f'word {w}\n' for w in words) + ''.join(f'arrow {v} {k} {s}\n' for v in range(n) for s in range(len(words)) if words[s] != words[v] for k in (('push', 'pull') if s < n else ('pull',))) + ''.join(f'given {v}\n' for v in range(n, len(words))) + (f'without {WITHOUT}\n' if WITHOUT else '')
    began = time.time(); p = subprocess.run([EXE, 'build', '--steps', str(steps), '--builders', '1', '--seeds', str(seeds)], input=t, capture_output=True, text=True); m = re.search(r'\[([\d, ]+)\] \d+ ms each', p.stdout)
    pls = [int(x) for x in m[1].split(',')] if m else []; return dict(word=word, moves=word.count('1'), cycle=c, lags=lags, steps=steps, without=WITHOUT, pls=pls, pl=min(pls, default=None), seconds=round(time.time() - began, 1), said=(p.stdout + p.stderr).strip()[-150:])
if __name__ == '__main__':
    out, steps, seeds, jobs = sys.argv[1], *map(int, sys.argv[2:5]); count = int(sys.argv[5]) if len(sys.argv) > 5 else 1; tries = int(sys.argv[6]) if len(sys.argv) > 6 else 1; rng = random.Random(1); words = sys.stdin.read().split()
    todo = [(w, [0] + [rng.randrange(0, len(w), 1 + (len(w) % 2 == 0)) for _ in range(count - 1)]) for _ in range(tries) for w in words]
    with open(out, 'a') as f, ThreadPoolExecutor(jobs) as pool:
        for r in pool.map(build, todo): f.write(json.dumps(r) + '\n'); f.flush(); print(f"{r['moves']}/{r['cycle']} {r['word']} starts {r['lags']}: {r['pls']} {r['seconds']} s {'' if r['pls'] else r['said']}", flush=True)
