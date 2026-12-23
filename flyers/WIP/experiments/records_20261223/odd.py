"""Odd timings of 3.33 bps: builds each word pattern with 3 to 12 segments and free arrows, seed after seed, and keeps the lightest flyer of each.
A pattern of 3, 6 or 9 ticks is written several times over, as a piston takes longer than that to come round. Of each pattern the segments have every shift by turns.
odd.py EXE OUT SECONDS"""
import concurrent.futures, os, random, re, subprocess, sys, threading, time
exe, out, end = sys.argv[1], sys.argv[2], time.time() + float(sys.argv[3])
os.makedirs(out, exist_ok=True)
def shifts(word, by, times): return [((word[-i:] + word[:-i]) if i else word) * times for i in by]
kinds = {'mv4': (shifts('100', (0, 1, 2), 4), range(3, 9)), 'mmwmmw': (shifts('101000', (0, 2, 4), 2), range(3, 13)),
         'mmwmmw_all': (shifts('101000', (0, 2, 4, 1, 3, 5), 2), (4, 6, 8)),
         '9rt_mmmwww_x4': (shifts('101010000', (0, 3, 6), 4), (3, 4, 6)), '9rt_mmwmw_x4': (shifts('101001000', (0, 3, 6), 4), (4, 6)),
         '9rt_mmmwww_all_x2': (shifts('101010000', (0, 2, 4, 6, 8, 1, 3, 5, 7), 2), (5, 6, 9))}
best, dead = {}, set()
def run(job):
    kind, n, seed = job
    if time.time() > end or (kind, n) in dead: return
    words, name = kinds[kind][0], f'{out}/{kind}_{n}_{seed}'
    with open(name + '.t', 'w') as f: f.write(''.join(f'word {words[i % len(words)]}\n' for i in range(n)))
    try:
        p = subprocess.run([exe, 'build', '--timing', name + '.t', '--seed', str(seed), '-o', name + '.flyer'], capture_output=True, text=True, timeout=400); o = p.stdout + p.stderr
    except subprocess.TimeoutExpired: o = 'more than 400 s'
    os.remove(name + '.t')
    got = re.search(r'loads \[(.*?)\], flies \(0', o)
    if not got:
        dead.add((kind, n)); print(kind, n, 'dropped:', o.strip()[:70], flush=True); return
    pl = max(map(int, got[1].split(',')))
    old = best.get((kind, n))
    if old and old[0] <= pl: os.remove(name + '.flyer'); return
    if old: os.remove(old[1])
    best[kind, n] = pl, name + '.flyer', seed
first = random.randrange(1000, 10 ** 6)
jobs = ((k, n, first + s) for s in range(10 ** 4) for k, (_, sizes) in kinds.items() for n in sizes)
def worker():
    while time.time() < end:
        with lock: job = next(jobs)
        run(job)
lock = threading.Lock()
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for f in [pool.submit(worker) for _ in range(2)]: f.result()
for (kind, n), (pl, file, seed) in sorted(best.items()): print(kind, n, 'segments: PL', pl, 'seed', seed - first, file)
