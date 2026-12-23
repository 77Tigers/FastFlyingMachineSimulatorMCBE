"""Grows flyers from nearly good ones: adds helper segments, takes some out, changes a word, with any arrows, always building on from the blocks of a light flyer.
How good a flyer is: score.py.
grow.py EXE OUT SECONDS TARGET_PL MOST_SEGMENTS STEPS FLYER...   (the exe may read GROW: how steep the price of the heaviest segment is)"""
from score import read as measure, score
import glob, itertools, math, os, random, re, subprocess, sys, time
exe, out, seconds, target, most, steps, *flyers = sys.argv[1:]
os.makedirs(out, exist_ok=True)
uneven = float(os.environ.get('UNEVEN', .25))  # so many of the new words do not have all moves in a row; planning those takes long
target, most, end, rng = int(target), int(most), time.time() + float(seconds), random.Random()
flyers = [f for pattern in flyers for f in glob.glob(pattern)]

def read(file):
    words = [l[5:] for l in subprocess.run([exe, 'timing', file], capture_output=True, text=True).stdout.split('\n') if l.startswith('word')]
    moves, arrows = measure(exe, file)
    return [max(m) for m in moves], words, score(moves, arrows, target)

pool = []
def add(file, loads, words, far):
    kind = tuple(sorted(words)); one = dict(file=file, loads=loads, words=words, score=far, tried=0, kind=kind)
    old = next((p for p in pool if p['kind'] == kind), None)
    if old and old['score'] <= one['score']: return False
    if old: pool.remove(old)
    pool.append(one); pool.sort(key=lambda p: p['score']); del pool[24:]
    return one in pool

for f in flyers:
    try: add(f, *read(f))
    except (ValueError, IndexError): print('cannot be read:', f)
c, m = len(pool[0]['words'][0]), pool[0]['words'][0].count('1')
every = [''.join('1' if t in at else '0' for t in range(c)) for at in itertools.combinations(range(0, c, 2), m)]
row = [w for w in every if sum(w[t] == '1' and w[(t + 2) % c] == '0' for t in range(0, c, 2)) == 1]
word = lambda: rng.choice(row if rng.random() >= uneven else every)
k = 0
while time.time() < end and max(pool[0]['loads']) > target:
    k += 1
    base = min(rng.sample(pool, min(3, len(pool))), key=lambda p: p['score'] * (1 + p['tried']) ** .2); base['tried'] += 1
    words, edit = list(base['words']), rng.choice(['add', 'add', 'two', 'word', 'goes', 'same'])
    if edit in ('add', 'two') and len(words) < most: words += [word() for _ in range(1 if edit == 'add' else 2)]
    if edit == 'word': words[rng.randrange(len(words))] = word()
    if edit == 'goes': words.pop(rng.randrange(len(words)))
    name = f'{out}/{os.getpid()}_{k}'
    open(name + '.t', 'w').write(''.join(f'word {w}\n' for w in words))
    grow = rng.choice(['1.6', '2', '2.6'])
    try:
        o = subprocess.run([exe, 'build', '--from', base['file'], '--timing', name + '.t', '--seed', str(rng.randrange(1 << 20)), '--steps', steps, '-o', name + '.flyer'],
                           capture_output=True, text=True, env=os.environ | {'GROW': grow}, timeout=60).stdout
    except subprocess.TimeoutExpired: o = ''
    got = re.search(r'loads \[(.*?)\], flies \(0', o)
    os.remove(name + '.t')
    if not got: continue
    before = pool[0]['score']
    loads, _, far = read(name + '.flyer')
    if not add(name + '.flyer', loads, words, far): os.remove(name + '.flyer'); continue
    if pool[0]['score'] < before:
        pl = max(loads); print(f'{k} {edit} {len(words)} segments: PL {pl} x {loads.count(pl)}, mean {sum(loads) / len(loads):.2f}, score {pool[0]["score"]:.4f}, {name}.flyer', flush=True)
print(k, 'tries; best', [(max(p['loads']), p['loads'].count(max(p['loads'])), len(p['loads']), round(p['score'], 4)) for p in pool[:6]], pool[0]['file'])
