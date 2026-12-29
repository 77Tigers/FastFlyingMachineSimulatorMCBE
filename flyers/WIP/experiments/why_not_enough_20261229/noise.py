"""Random weights per segment while it goes on from an ordinary flyer (out/made, 1 x the steps): noise.py EXE FACTOR SEEDS WAY.. , ways as in compare.py (NOISE=1,NOISE_KEEP=0), the first one is what the others are compared with."""
import json, math, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, factor, seeds, ways = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]; names = [n for n in compare.BANK['tune'].split() + compare.BANK['held'].split() if os.path.exists(f'out/made/{n}_1.0_1.flyer')]
def one(job):
    n, s, w = job; t = compare.timing(n); steps = int(factor * 4e6 / (40 + sum(l.count('1') for l in open(t) if l.startswith('word')))); start = f'out/made/{n}_1.0_{s}.flyer'; out = f'out/noise_{os.getpid()}_{n}_{s}_{ways.index(w)}.flyer'
    l = graphs.loads_in(subprocess.run([exe, 'build', '--timing', t, '--from', start, '--steps', str(steps), '--seed', str(s), '-o', out], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', **compare.settings(w, n))).stdout)
    # How much is still as it was, see alike.py.
    same = None
    if os.path.exists(out): same = kept(n, start, out); os.remove(out)
    return (next_step.level(l) if l else None, same)
argv, sys.argv = sys.argv, ['', sys.argv[1], '1', '1', '']; import alike; sys.argv = argv
def kept(n, a, b): return alike.alike(alike.read(n, a)[1], alike.read(n, b)[1])
if __name__ == '__main__':
    jobs = [(n, s, w) for n in names for s in range(1, seeds + 1) for w in ways]
    with ThreadPoolExecutor(2) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
    json.dump([[*k, *v] for k, v in got.items()], open(f'out/noise_from_{factor}.json', 'w'))
    for w in ways:
        d = [st.mean(got[n, s, w][0] - got[n, s, ways[0]][0] for s in range(1, seeds + 1)) for n in names]; same = [got[n, s, w][1] for n in names for s in range(1, seeds + 1) if got[n, s, w][1] is not None]
        print(f'{w:24} {st.mean(d):+.3f} +- {st.stdev(d) / math.sqrt(len(d)):.3f}, lighter {sum(x < -1e-9 for x in d)}, heavier {sum(x > 1e-9 for x in d)} of {len(d)} graphs; still as it was: {st.mean(same) if same else -1:.2f}', flush=True)
