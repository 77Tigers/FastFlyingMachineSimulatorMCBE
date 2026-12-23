"""Searches over graphs, and builds each one from scratch, so nothing hangs on the blocks of an older flyer: the builder's pressure needs room to move work around.
A new graph is one of the pool in which the arrows into a few segments are free (the builder chooses), after a segment came, went or got another word, or none of that.
graphs.py EXE OUT SECONDS TARGET_PL MOST_SEGMENTS FLYER...   Graded by the blocks above the target, sum of 2^(L - target) - 1, then by the mean load."""
import collections, concurrent.futures, glob, os, random, re, subprocess, sys, threading, time
exe, out, end, target, most = sys.argv[1], sys.argv[2], time.time() + float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
os.makedirs(out, exist_ok=True)
lock, rng, count, seen = threading.Lock(), random.Random(), 0, collections.Counter()
def ask(*what): return subprocess.run([exe, *what], capture_output=True, text=True).stdout.split('\n')
def grade(loads): return sum(2 ** (l - target) - 1 for l in loads if l > target) + .02 * sum(loads) / len(loads)
def read(file):
    """Words, dots, and per segment its arrows."""
    lines = ask('timing', file)
    words, into, dots = [l[5:] for l in lines if l.startswith('word')], collections.defaultdict(list), [l for l in lines if l.startswith('dot')]
    for l in lines:
        if l.startswith('arrow'): into[int(l.split()[1])].append(l)
    loads = [int(x) for x in re.findall(r'\d+', next(l for l in lines if l.startswith('loads')))]
    return grade(loads), file, words, dict(into), dots, loads
pool = [read(f) for p in sys.argv[6:] for f in glob.glob(p)]
pool.sort(key=lambda p: p[0])
c, m = len(pool[0][2][0]), pool[0][2][0].count('1')
row = [''.join('1' if (t - a) % c < 2 * m and (t - a) % 2 == 0 else '0' for t in range(c)) for a in range(0, c, 2)]

def change(one):
    _, _, words, into, dots, loads = one
    words, n = list(words), len(words)
    # Free: segments beside the heavy ones first.
    heavy = [s for s in range(n) if loads[s] > target]
    near = {s for s in range(n) for l in into.get(s, []) if s in heavy or int(l.split()[3]) in heavy} | set(heavy)
    free = set(rng.sample(sorted(near) or range(n), min(len(near) or n, rng.randint(1, 4)))) | set(rng.sample(range(n), rng.randint(0, 2)))
    edit, name = rng.choice(['same', 'same', 'add', 'goes', 'word']), {s: s for s in range(n)}
    if dots: free = set(range(n))   # a dot names its segments: easier to free all
    if edit == 'add' and n < most: words.append(rng.choice(row)); free.add(n)
    if edit == 'word': s = rng.randrange(n); words[s] = rng.choice(row); free |= {s} | {v for v in into for l in into[v] if int(l.split()[3]) == s}
    if edit == 'goes' and n > 5:
        s = min(rng.sample(range(n), 4), key=lambda s: loads[s])
        free |= {v for v in into for l in into[v] if int(l.split()[3]) == s}
        words.pop(s); name = {o: o - (o > s) for o in range(n) if o != s}
        free = {name[f] for f in free if f in name}
    old = {name[v]: ls for v, ls in into.items() if v in name}
    lines = [f'word {w}' for w in words]
    every = collections.defaultdict(list)
    for l in ask('free', *words):
        if l.startswith('arrow'): every[int(l.split()[1])].append(l)
    for v in range(len(words)):
        if v in free or v not in old: lines += every[v]
        else:
            for l in old[v]: a = l.split(); a[1], a[3] = str(v), str(name[int(a[3])]); lines.append(' '.join(a))
    return edit, '\n'.join(lines) + '\n'

def worker():
    global count
    while time.time() < end and not (pool[0][0] < 1 and max(pool[0][5]) <= target):
        with lock: count += 1; k = count; one = min(rng.sample(pool, min(3, len(pool))), key=lambda p: p[0])
        edit, timing = change(one); name = f'{out}/{os.getpid()}_{k}'
        with open(name + '.t', 'w') as f: f.write(timing)
        try: o = subprocess.run([exe, 'build', '--timing', name + '.t', '--seed', str(rng.randrange(1 << 20)), '-o', name + '.flyer'], capture_output=True, text=True, timeout=60).stdout
        except subprocess.TimeoutExpired: o = ''
        os.remove(name + '.t')
        if not re.search(r'flies \(0', o): seen['none'] += 1; continue
        new = read(name + '.flyer')
        with lock:
            seen[sum(l > target for l in new[5])] += 1
            best = pool[0][0]
            if any(p[5] == new[5] for p in pool): os.remove(name + '.flyer'); continue
            pool.append(new); pool.sort(key=lambda p: p[0]); gone = pool[30:]; del pool[30:]
            if new in gone: os.remove(name + '.flyer')
            if new[0] < best: print(f'{int(end - time.time())} s left, {edit}: {new[0]:.3f} {sorted(new[5], reverse=True)} {name}.flyer', flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as threads:
    for f in [threads.submit(worker) for _ in range(2)]: f.result()
print('done', count, 'builds; so many segments too heavy:', sorted(seen.items(), key=str)); [print(f'{p[0]:.3f}', sorted(p[5], reverse=True), p[1][-30:]) for p in pool[:5]]
