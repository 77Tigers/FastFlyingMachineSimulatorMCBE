"""Goes on from flyers with free arrows and the same words: builds from one of the lightest of its kind, seed after seed, and keeps the 6 lightest of each kind.
polish.py EXE OUT SECONDS FLYER...   (kinds: flyers with the same words)"""
import concurrent.futures, os, random, re, subprocess, sys, threading, time
exe, out, end = sys.argv[1], sys.argv[2], time.time() + float(sys.argv[3])
os.makedirs(out, exist_ok=True)
pools, tried, lock, rng, count = {}, {}, threading.Lock(), random.Random(), 0
def rank(loads): return sorted(loads, reverse=True)
for f in sys.argv[4:]:
    o = subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout.split('\n')
    words = [l for l in o if l.startswith('word')]
    pools.setdefault(tuple(sorted(words)), []).append((rank([int(x) for x in re.findall(r'\d+', next(l for l in o if l.startswith('loads')))]), f))
def worker():
    global count
    while time.time() < end:
        with lock:
            count += 1; k = count
            kind = min(pools, key=lambda p: tried.get(p, 0)); tried[kind] = tried.get(kind, 0) + 1
            base = rng.choice(pools[kind])[1]
        name = f'{out}/{os.getpid()}_{k}'
        open(name + '.t', 'w').write('\n'.join(kind) + '\n')
        old = [] if rng.random() < .4 else ['--from', base]
        try: o = subprocess.run([exe, 'build', *old, '--timing', name + '.t', '--seed', str(rng.randrange(1 << 20)), '-o', name + '.flyer'], capture_output=True, text=True, timeout=400).stdout
        except subprocess.TimeoutExpired: o = ''
        os.remove(name + '.t')
        got = re.search(r'loads \[(.*?)\], flies \(0', o)
        if not got: continue
        loads = rank([int(x) for x in got[1].split(',')])
        with lock:
            pool = pools[kind]; best = min(pool)[0]
            if any(loads == p[0] for p in pool): os.remove(name + '.flyer'); continue
            pool.append((loads, name + '.flyer')); pool.sort(); del pool[6:]
            if loads < best: print(f'{int(end - time.time())} s left, {len(kind)} segments, {kind[0]}: {loads} {"from" if old else "new"} {name}.flyer', flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for f in [pool.submit(worker) for _ in range(2)]: f.result()
print('done', count); [print(tried[k], len(k), 'segments', k[0], pools[k][0]) for k in pools]
