"""Which holes can the builder fill again? holes.py EXE SEEDS FACTOR GRAPHS [ENV=..]: every segment of the flyer of the bank once: everything that moves it or that it moves goes out, and is built again. Shows per segment how many pistons went out, its load, how often it became as light as before, and the middle level. Lines go to out/holes.jsonl."""
import collections, json, os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, seeds, factor, names, more = os.path.abspath(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4].split(','), sys.argv[5:]
def one(job):
    n, seg, seed = job; words = [l for l in open(compare.timing(n)) if l.startswith('word')]; steps = int(factor * 4_000_000 / (40 + sum(w.count('1') for w in words)))
    said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', str(steps), '--seed', str(seed), '--from', compare.bank(n)], capture_output=True, text=True, env=dict(os.environ, BREAK='1', BREAK_SEG=str(seg), SHOW='1', **dict(m.split('=') for m in more))).stdout
    m = re.search(r'^broken \[(\d+)\] (\d+) of (\d+) pistons, load \[(\d+)\]', said, re.M); l = graphs.loads_in(said)
    return dict(graph=n, seg=seg, seed=seed, factor=factor, more=more, out=int(m[2]), load=int(m[4]), level=next_step.level(l) if l else 99, loads=l)
with ThreadPoolExecutor(2) as pool, open(f'{compare.HERE}/out/holes.jsonl', 'a') as log:
    for n in names:
        good = next_step.level(graphs.look(exe, compare.bank(n))[1]); size = sum(l.startswith('word') for l in open(compare.timing(n))); by = collections.defaultdict(list)
        for r in pool.map(one, [(n, s, k) for s in range(size) for k in range(1, seeds + 1)]): r['good'] = good; log.write(json.dumps(r) + '\n'); by[r['seg']].append(r)
        print(f'{n} {good:.2f}: segment (load, pistons out) as light again, middle level')
        print('   ', ' | '.join(f"{s} ({v[0]['load']}, {v[0]['out']}) {sum(r['level'] <= good + 1e-6 for r in v)}/{len(v)} {st.median(r['level'] for r in v):.1f}" for s, v in by.items()), flush=True)
