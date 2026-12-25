"""Graphs for words of several rounds, like 3 moves and 2 moves in turns: rounds.py OUT SECONDS STEPS SEEDS NAME=GRAPH..   GRAPH: WORD;PHASE,PHASE..;ARROW ARROW..
ARROW: 1p3x2 is segment 1 pushes 3 twice, 1l3 pulls it once; *+1p3 is every segment pushes the one 1 before it: `*+K` brings for each segment i the one K further in the list."""
import sys, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))

def timing(graph):
    word, phases, arrows = graph.split(';'); phases = [int(p) % len(word) for p in phases.split(',')]; n = len(phases); lines = ['word ' + (word[-p:] + word[:-p] if p else word) for p in phases]; total = {}
    for a in arrows.split():
        by, kind, to, count = re.fullmatch(r'(\*[+-]\d+|\d+)(p|l)(\d*)(?:x(\d+))?', a).groups()
        pairs = [((i + int(by[1:])) % n, i) for i in range(n)] if by[0] == '*' else [(int(by), int(to))]
        for s, v in pairs: total[v, kind, s] = total.get((v, kind, s), 0) + int(count or 1)
    return '\n'.join(lines + [f"arrow {v} {'push' if k == 'p' else 'pull'} {s} {c}" for (v, k, s), c in sorted(total.items())]) + '\n'

def build(job):
    name, text, out, steps, seed, end = job
    if time.time() > end: return 999, name, seed, 'no time'
    path = f'{out}/{name}_{seed}'; open(path + '.t', 'w').write(text)
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '-o', path + '.flyer'], capture_output=True, text=True)
    said = (said.stdout or said.stderr).strip(); pl = re.search(r'PL (\d+)', said)
    return int(pl[1]) if pl else 999, name, seed, said.split(' ms')[0][:170]

if __name__ == '__main__':
    out, seconds, steps, seeds = sys.argv[1], *map(int, sys.argv[2:5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
    jobs = [(name, timing(graph), out, steps, seed, end) for seed in range(1, seeds + 1) for name, graph in (a.split('=', 1) for a in sys.argv[5:])]
    with ThreadPoolExecutor(10) as pool:
        for got in sorted(pool.map(build, jobs)): print(*got)
