"""Break and mend, again and again: mend.py EXE SECONDS FACTOR KS START.. : from a flyer (START = graph=file, or a graph of compare.py: then its own build with the usual steps) k random segments that hang together are taken out and built again with FACTOR times the usual steps; the lighter or equally light flyer goes on. Beside it for the same seconds: `on`, builds that go on from the best without breaking anything (each 4 x as long as those), and `new`, the series of `build` from nothing. Lines to out/mend.jsonl, flyers to out/mend/."""
import json, os, random, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, seconds, factor, ks = os.path.abspath(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), list(map(int, sys.argv[4].split(','))); os.makedirs(f'{compare.HERE}/out/mend', exist_ok=True)
WAYS = os.environ.get('WAYS', 'mend,on,new').split(','); SEED = int(os.environ.get('SEED', 1))
worth = lambda l: (next_step.level(l), sum(1.6 ** x for x in l))
def build(n, steps, seed, out, start=None, **env):
    said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--seed', str(seed), '-o', out, *(['--steps', str(steps)] if steps else []), *(['--from', start] if start else [])], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', **env)).stdout
    return graphs.loads_in(said) if '(0 problems)' in said else None
def run(job):
    n, way = job; n, _, file = n.partition('='); rnd = random.Random(f'{n}{SEED}'); usual = 4_000_000 / (40 + sum(l.split()[1].count('1') for l in open(compare.timing(n)) if l.startswith('word')))
    path = f'{compare.HERE}/out/mend/{n}_{way}_{SEED}'; best = path + '.flyer'; tmp = path + '_try.flyer'
    if file: shutil.copy(file, best); loads = graphs.look(exe, best)[1]
    else: loads = build(n, int(usual), SEED, best)
    first = loads; began = time.time(); curve = [(0, *worth(loads))]; tries = wins = 0
    while time.time() - began < seconds:
        tries += 1; seed = rnd.randrange(1 << 30)
        if way == 'mend': got = build(n, int(factor * usual), seed, tmp, best, BREAK=str(rnd.choice(ks)), BREAK_SEED=str(seed))
        elif way == 'on': got = build(n, int(4 * factor * usual), seed, tmp, best)
        else: got = build(n, int(usual * 2 ** ((tries - 1) // 2)), seed, tmp)
        if got and worth(got) <= worth(loads):
            wins += worth(got) < worth(loads); loads = got; os.replace(tmp, best); curve.append((round(time.time() - began, 1), *worth(loads)))
    if os.path.exists(tmp): os.remove(tmp)
    r = dict(graph=n, start=file, way=way, seed=SEED, seconds=seconds, factor=factor, ks=ks, first=first, loads=loads, tries=tries, wins=wins, curve=curve)
    with open(f'{compare.HERE}/out/mend.jsonl', 'a') as log: log.write(json.dumps(r) + '\n')
    return r
names = sys.argv[5:]; jobs = [(n, w) for n in names for w in WAYS]; got = {}
with ThreadPoolExecutor(2) as pool:
    for j, r in zip(jobs, pool.map(run, jobs)): got[j] = r
for n in names: print(f'{n[:40]:40}', ' | '.join(f"{w}: {next_step.level(got[n, w]['first']):.2f} -> {next_step.level(got[n, w]['loads']):.2f} ({got[n, w]['wins']} of {got[n, w]['tries']})" for w in WAYS), flush=True)
