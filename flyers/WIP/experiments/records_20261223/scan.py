"""Looks for graphs with little work in all: short builds with free arrows and any number of segments per word, graded by the mean load, not by the PL.
What a graph needs on average stays about the same however long it is built; long.py then spreads it out.
scan.py EXE OUT SECONDS LEAST-MOST WORD...   (segments; the words to choose from). Keeps the 40 lowest means."""
import concurrent.futures, os, random, re, subprocess, sys, threading, time
exe, out, end, words = sys.argv[1], sys.argv[2], time.time() + float(sys.argv[3]), sys.argv[5:]
least, most = map(int, sys.argv[4].split('-'))
os.makedirs(out, exist_ok=True)
keep, lock, rng, tries, per = [], threading.Lock(), random.Random(), 0, {}
def worker():
    global tries
    while time.time() < end:
        with lock:
            tries += 1; name = f'{out}/{os.getpid()}_{tries}'; n = rng.randint(least, most)
            chosen = words[:n] + [rng.choice(words) for _ in range(n - len(words))]; seed = rng.randrange(1 << 20)
        with open(name + '.t', 'w') as f: f.write(''.join(f'word {w}\n' for w in chosen))
        try: o = subprocess.run([exe, 'build', '--timing', name + '.t', '--seed', str(seed), '-o', name + '.flyer'], capture_output=True, text=True, timeout=120).stdout
        except subprocess.TimeoutExpired: o = ''
        os.remove(name + '.t')
        got = re.search(r'loads \[(.*?)\], flies \(0', o)
        if not got: continue
        loads = [int(l) for l in got[1].split(',')]; mean = sum(loads) / n
        with lock:
            per.setdefault(n, []).append((mean, max(loads)))
            keep.append((mean, max(loads), n, name + '.flyer')); keep.sort()
            for one in keep[40:]: os.remove(one[3])
            del keep[40:]
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for f in [pool.submit(worker) for _ in range(2)]: f.result()
print(tries, 'tries')
for n, all in sorted(per.items()): print(n, 'segments:', len(all), f'builds, lowest mean {min(all)[0]:.2f}, usual {sum(a[0] for a in all) / len(all):.2f}, lowest PL {min(a[1] for a in all)}')
for one in keep[:15]: print(f'mean {one[0]:.2f} PL {one[1]} n {one[2]} {one[3]}')
