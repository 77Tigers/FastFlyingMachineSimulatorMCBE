"""Loops of any words of 4 moves in 12 ticks, odd ticks too, all arrows allowed: any_words.py EXE OUT SECONDS STEPS SEED SEGMENTS [KIND]   KIND: at least one segment of this kind (rests like 1111 for mv4, see who_can.py).
Prints the lightest per set of kinds."""
import sys, os, re, itertools, random, subprocess, time, collections
from concurrent.futures import ThreadPoolExecutor
exe, out, seconds, steps, seed = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); sizes = list(map(int, sys.argv[6].split(','))); must = sys.argv[7] if sys.argv[7:] else ''
os.makedirs(out, exist_ok=True); end = time.time() + seconds; rng = random.Random(seed); C = 12
words = [p for p in itertools.combinations(range(C), 4) if all((b - a) % C >= 2 for a, b in zip(p, p[1:] + p[:1]))]; text = lambda w: ''.join('1' if t in w else '0' for t in range(C))
def kind(p): r = [(b - a) % C - 2 for a, b in zip(p, p[1:] + p[:1])]; return min(''.join(map(str, r[i:] + r[:i])) for i in range(4))
kinds = collections.defaultdict(list)
for w in words: kinds[kind(w)].append(w)
def draw(): return [rng.choice(kinds[k]) for k in ([must] if must else []) + [rng.choice(sorted(kinds)) for _ in range(rng.choice(sizes) - bool(must))]]
def build(job):
    i, ws = job
    if time.time() > end: return None
    p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join('word ' + text(w) for w in ws) + '\n')
    try: said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', steps, '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True, timeout=30).stdout
    except subprocess.TimeoutExpired: return None
    m = re.search(r'PL (\d+), loads \[(.*?)\]', said); return (int(m[1]) if m else 999, ' '.join(sorted(map(kind, ws))), i, m and m[2])
with ThreadPoolExecutor(12) as pool: got = [g for g in pool.map(build, enumerate(draw() for _ in range(20000))) if g]
built = [g for g in got if g[0] < 999]; print(len(got), 'tried', len(built), 'built'); seen = set()
for g in sorted(built):
    if g[1] not in seen: seen.add(g[1]); print(*g)
    if len(seen) == 12: break
least = collections.defaultdict(lambda: 999)
for pl, ks, *_ in built:
    for k in set(ks.split()): least[k] = min(least[k], pl)
print('lightest with each kind:', dict(sorted(least.items(), key=lambda x: x[1])))
