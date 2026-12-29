"""Holes that are never filled although every place is known: does a dearer side or power block now and then help? holes_wild.py EXE GRAPH SEGS SEEDS"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, n, segs, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], [int(s) for s in sys.argv[3].split(',')], int(sys.argv[4])
words = [l for l in open(compare.timing(n)) if l.startswith('word')]; usual = 4_000_000 / (40 + sum(w.count('1') for w in words)); good = next_step.level(graphs.look(exe, compare.bank(n))[1])
def one(job):
    s, k, f, env = job; r = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', str(int(f * usual)), '--seed', str(k), '--from', compare.bank(n)], capture_output=True, text=True, env=dict(os.environ, BREAK='1', BREAK_SEG=str(s), SHOW='1', **env)).stdout
    l = graphs.loads_in(r); return next_step.level(l) if l else 99
for f in (.1, .5):
    for env in ({}, dict(WILD='30/1'), dict(WILD='30/3'), dict(KNOW='hole'), dict(KNOW='hole', WILD='30/1'), dict(KNOW='hole', WILD='30/3'), dict(KNOW='hole', WILD='100/3')):
        with ThreadPoolExecutor(3) as pool: got = {s: list(pool.map(one, [(s, k, f, env) for k in range(1, seeds + 1)])) for s in segs}
        print(f, env, ' | '.join(f'{s}: {sum(x <= good + 1e-6 for x in v)}/{len(v)} best {min(v):.1f}' for s, v in got.items()), flush=True)
