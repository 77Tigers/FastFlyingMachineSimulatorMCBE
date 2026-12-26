"""Many builds of one small graph, one thread each: small.py run EXE GRAPH.t OUT.jsonl STEPS FIRST LAST    (EXE prints BLOCKS with END). Do they end in a few kinds, or on a slope?"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs


def run(exe, file, out, steps, first, last):
    exe = os.path.abspath(exe); text = open(file).read()

    def one(seed):
        said = subprocess.run([exe, 'build', '--timing', file, '--steps', steps, '--builders', '1', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1'})
        lines = said.stderr.splitlines(); blocks = next((json.loads(x[7:]) for x in lines if x.startswith('BLOCKS')), None)
        return json.dumps(dict(seed=seed, steps=int(steps), text=text, loads=graphs.loads_in(said.stdout), flies='(0 problems)' in said.stdout, rounds=[float(x.split()[2]) if x.split()[2] != '-' else None for x in lines if x.startswith('ROUND')], last=blocks)) + '\n'
    with ThreadPoolExecutor(14) as pool, open(out, 'a') as f:
        for row in pool.map(one, range(int(first), int(last) + 1)): f.write(row)


if __name__ == '__main__': run(*sys.argv[2:])
