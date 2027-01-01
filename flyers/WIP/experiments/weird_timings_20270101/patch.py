"""The middle of a repeating pattern, built: a chain of segments with any rhythm, of which the first and last few are moved from outside (`given`), so there is no back and no front.

usage: python patch.py OUT.jsonl STEPS SEEDS JOBS LONG SHIFT WORD..     (or words from standard input)

Segment n begins SHIFT ticks before segment n-1. Who moves whom is free: the builder chooses, from everything that the timing allows within 3 segments on both sides.
One line per build: the loads of the segments in the middle, and the heaviest of all (the builder makes that as light as it can)."""
import json, os, re, subprocess, sys, time, random
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); EXE = os.environ.get('EXE') or os.path.join(HERE, '../../../../target/release/graph-construct.exe')
WITHOUT = os.environ.get('WITHOUT', 'observer rod stone terracotta')    # blocks to leave out: planning is much quicker without these
NEAR = int(os.environ.get('NEAR', 3))
def turn(word, d): d %= len(word); return word[-d:] + word[:-d] if d else word
def text(word, long, shift, ends=2, near=NEAR):
    words = [turn(word, -shift * n) for n in range(long)]; inner = range(ends, long - ends)
    arrows = [f'arrow {v} {k} {s}' for v in inner for s in range(long) if 0 < abs(s - v) <= near and words[s] != words[v] for k in ('push', 'pull')]
    return ''.join(f'word {w}\n' for w in words) + '\n'.join(arrows) + '\n' + ''.join(f'given {v}\n' for v in range(long) if v not in inner) + (f"without {WITHOUT}\n" if WITHOUT else ''), inner
def build(job):
    word, seed = job; t, inner = text(word, long, shift); name = os.path.join(HERE, 'out', 'patch', f"{word}_{long}_{shift}_{seed}_{steps}_{len(WITHOUT)}"); open(name + '.t', 'w').write(t); began = time.time()
    p = subprocess.run([EXE, 'build', '--timing', name + '.t', '--steps', str(steps), '--builders', '1', '--seed', str(seed), '-o', name + '.txt'], capture_output=True, text=True)
    m = re.search(r'loads \[([^\]]*)\]', p.stdout); loads = [int(x) for x in m[1].split(',')] if m else None
    return dict(word=word, moves=word.count('1'), cycle=len(word), long=long, shift=shift, steps=steps, seed=seed, without=WITHOUT, near=NEAR, pl=max(loads) if loads else None, middle=[loads[i] for i in inner] if loads else None, loads=loads, seconds=round(time.time() - began, 1), said=(p.stdout + p.stderr).strip()[-200:], timing=t)
if __name__ == '__main__':
    out, steps, seeds, jobs, long, shift = sys.argv[1], *map(int, sys.argv[2:7]); words = sys.argv[7:] or sys.stdin.read().split(); os.makedirs(os.path.join(HERE, 'out', 'patch'), exist_ok=True)
    with open(out, 'a') as f, ThreadPoolExecutor(jobs) as pool:
        for r in pool.map(build, [(w, s) for s in range(1, seeds + 1) for w in words]):
            f.write(json.dumps(r) + '\n'); f.flush(); print(f"{r['moves']}/{r['cycle']} {r['word']} x{long}: PL {r['pl']} {r['loads']} {r['seconds']} s {'' if r['pl'] else r['said'][:150]}", flush=True)
