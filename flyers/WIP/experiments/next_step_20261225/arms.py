"""Is it a cause that the hub is inside the ring of its partners? The same builds three times: as always, with changes forbidden that bring the hub out, and with those that bring it in.
    arms.py run EXE FATE.jsonl OUT.jsonl MOVES SEEDS    all graphs of that speed with a hub
    arms.py show OUT.jsonl"""
import subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *


def run(exe, log, out, moves, seeds):
    exe, tmp = os.path.abspath(exe), tempfile.mkdtemp(); texts = [x for x in dict.fromkeys(r['text'] for r in t.graphs.rows_of(log)) if x.split()[1].count('1') == int(moves) and wheels(x)]
    for i, x in enumerate(texts):
        with open(f'{tmp}/{i}.t', 'w') as f: f.write(x)

    def one(job):
        seed, i, arm = job; h, p = wheels(texts[i])[0]
        said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(12000 * texts[i].count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1', 'HUB': ','.join(map(str, (h, *p))), **({} if arm == 'free' else {'ARM': arm})})
        blocks = next((json.loads(x[7:]) for x in said.stderr.splitlines() if x.startswith('BLOCKS')), None)
        with open(out, 'a') as f: f.write(json.dumps(dict(text=texts[i], seed=seed, arm=arm, loads=t.graphs.loads_in(said.stdout), flies='(0 problems)' in said.stdout, last=blocks)) + '\n')
    with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(s, i, a) for s in range(2001, 2001 + int(seeds)) for i in range(len(texts)) for a in ('free', 'in', 'out')]))


def show(out):
    of = {}
    for r in t.graphs.rows_of(out):
        if r['flies']: of[r['text'], r['seed'], r['arm']] = r
    texts = list(dict.fromkeys(k[0] for k in of)); total = collections.defaultdict(list)
    for x in texts:
        h, p = wheels(x)[0]; seeds = [s for s in sorted({k[1] for k in of if k[0] == x}) if all((x, s, a) in of for a in ('free', 'in', 'out'))]; e = {a: np.array([end(of[x, s, a]['loads']) for s in seeds]) for a in ('free', 'in', 'out')}
        print(f'{len(seeds)} seeds', ' | '.join(f'{a} {v.mean():.2f}, inside at the end {np.mean([around(of[x, s, a]["last"], h, p) > 0 for s in seeds]):.0%}, PL ' + ' '.join(f'{k}:{n}' for k, n in sorted(collections.Counter(max(of[x, s, a]['loads']) for s in seeds).items())) for a, v in e.items()))
        for a, b in (('in', 'out'), ('in', 'free'), ('out', 'free')): total[a, b] += list(e[a] - e[b])
    for (a, b), d in total.items(): print(f'{a} against {b}: {np.mean(d):+.3f} +- {np.std(d, ddof=1) / len(d) ** .5:.3f} ({len(d)} pairs)')


if __name__ == '__main__': dict(run=run, show=show)[sys.argv[1]](*sys.argv[2:])
