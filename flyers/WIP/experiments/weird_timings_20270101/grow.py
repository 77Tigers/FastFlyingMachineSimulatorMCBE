"""Grows a whole flyer from the back: first a few real segments behind some that are moved from outside (`given`), then more and more real ones, and at the end nothing is given any more.

usage: python grow.py NAME WORD SHIFT FIRST ADD LAST SEEDS JOBS STEPS     e.g. n4 101010100000 4 10 2 24 6 6 20000

Segment n begins SHIFT ticks before segment n-1; who moves whom is free, within NEAR (environment, 10). At every size SEEDS builds go on from the lightest ones of the size before (`next_step.level`), then the last ones without `given`.
Everything is kept in out/grow/NAME/, a line per build in log.jsonl."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../../../..'); sys.path.append(os.path.join(ROOT, 'tools')); import next_step
EXE = os.environ.get('EXE') or os.path.join(ROOT, 'target/release/graph-construct.exe'); NEAR = int(os.environ.get('NEAR', 10)); WITHOUT = os.environ.get('WITHOUT', 'rod stone terracotta'); GIVEN = int(os.environ.get('GIVEN', 2))
name, word, (shift, first, add, last, seeds, jobs, steps) = sys.argv[1], sys.argv[2], map(int, sys.argv[3:10]); out = os.path.join(HERE, 'out', 'grow', name); os.makedirs(out, exist_ok=True); c = len(word)
def turn(d): d %= c; return word[-d:] + word[:-d] if d else word
def text(long, given):
    words = [turn(-shift * n) for n in range(long)]; real = range(long - given)
    return ''.join(f'word {w}\n' for w in words) + ''.join(f'arrow {v} {k} {s}\n' for v in real for s in range(long) if 0 < abs(s - v) <= NEAR and words[s] != words[v] for k in (('push', 'pull') if s in real else ('pull',))) + ''.join(f'given {v}\n' for v in range(long - given, long)) + (f'without {WITHOUT}\n' if WITHOUT else '')
def build(job):
    long, given, seed, old = job; path = os.path.join(out, f'{long}_{given}_{seed}_{int(time.time() * 1000) % 10 ** 8}'); open(path + '.t', 'w').write(text(long, given)); began = time.time(); end = '.txt' if given else '.flyer'
    said = subprocess.run([EXE, 'build', '--timing', path + '.t', '--steps', str(steps * long // 10), '--builders', '1', '--seed', str(seed), '-o', path + end, *(['--from', old] if old else [])], capture_output=True, text=True); m = re.search(r'loads \[([^\]]*)\]', said.stdout)
    loads = [int(x) for x in m[1].split(',')] if m else None; r = dict(long=long, given=given, seed=seed, old=old, file=path + end, loads=loads, level=next_step.level(loads) if loads else None, seconds=round(time.time() - began, 1), said=(said.stdout + said.stderr)[-160:] if not loads else re.search(r'\], (.*?\))', said.stdout)[1])
    open(os.path.join(out, 'log.jsonl'), 'a').write(json.dumps(r) + '\n'); return r
if __name__ == '__main__':
    best = [None]
    for long, given in [*((n, GIVEN) for n in range(first, last, add)), (last, GIVEN), (last, 0), (last, 0)]:
        with ThreadPoolExecutor(jobs) as pool: got = [r for r in pool.map(build, [(long, given, s, best[s % len(best)]) for s in range(1, seeds + 1)])]
        good = sorted((r for r in got if r['loads'] and (given or '(0 problems)' in r['said'])), key=lambda r: r['level'])
        print(f'{long} segments, {given} given:', [round(r['level'], 2) for r in good], good[0]['loads'] if good else got[0]['said'], f"{max(r['seconds'] for r in got)} s", flush=True)
        if good: best = [r['file'] for r in good[:max(1, seeds // 3)]]
    print(best[0])
