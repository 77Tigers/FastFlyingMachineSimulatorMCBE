"""A back that is pulled 3 or 4 times: pulled_back.py OUT SECONDS STEPS SEED PULLS OTHERS [EVEN]   The back moves in slots 0 to 3. Its last moves are pulled, each by a segment that can, the first one is pushed by the
puller of the second (PULLS = 3) or pulled too (4). OTHERS more segments with any words; EVEN = 1: the pullers of slot 1 and 3 are plain mmmmww ones. Who moves the rest is up to the builder."""
import sys, os, re, subprocess, time, random, itertools
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
out, seconds, steps, seed, pulls, others = sys.argv[1], *map(int, sys.argv[2:7]); even = sys.argv[7:] == ['1']; os.makedirs(out, exist_ok=True); end = time.time() + seconds; rng = random.Random(seed)
base = {'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4)}; name = {}
for b in base:
    for k in range(6): name.setdefault(''.join('10' if (s - k) % 6 in base[b] else '00' for s in range(6)), f'{b}{k}')
word = {v: k for k, v in name.items()}; names = list(word)
def table(pair):
    said = subprocess.run([exe, 'behaviours', word[pair[0]], word[pair[1]]], capture_output=True, text=True).stdout if pair[0] != pair[1] else ''
    return pair, {(m[2], int(m[1]) // 2) for m in re.finditer(r'^0 +(\d+) (push|pull): (?!.*shoves)', said, re.M)}
with ThreadPoolExecutor(12) as pool: does = dict(pool.map(table, [(a, b) for a in names for b in names]))
can = [[x for x in names if ('pull', slot) in does['A0', x]] for slot in range(4)]
if even: can[1], can[3] = ['A2'], ['A4']
def graph():
    by = [rng.choice(can[s]) for s in range(4)]; one = {}
    if pulls == 3: by[0] = 'A2' if even else rng.choice([x for x in names if ('push', 0) in does['A0', x]])
    words = ['A0']; arrows = []
    for slot, x in enumerate(by):
        if x not in words[1:]: words.append(x)
        kind = 'push' if slot == 0 and pulls == 3 else 'pull'; key = (0, kind, words.index(x, 1)); one[key] = one.get(key, 0) + 1
    words += [rng.choice(names) for _ in range(others)]
    arrows = [f'arrow {v} {k} {s} {c}' for (v, k, s), c in one.items()] + [f'arrow {v} {k} {s}' for v in range(1, len(words)) for s in range(len(words)) if s != v for k in ('push', 'pull') if any(k == kind for kind, _ in does[words[v], words[s]])]
    for v in range(1, len(words)):
        if {t for s in range(len(words)) if s != v for _, t in does[words[v], words[s]]} != {t for t in range(6) if word[words[v]][2 * t] == '1'}: return None
    return words, arrows
def build(job):
    i, (words, arrows) = job
    if time.time() > end: return None
    p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join(['word ' + word[x] for x in words] + arrows) + '\n')
    try: m = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True, timeout=60).stdout)
    except subprocess.TimeoutExpired: return None
    if not m: return None
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), round(sum(got) / len(got), 1), f'{seed}_{i}', ' '.join(words), got
if __name__ == '__main__':
    seen = {}
    for _ in range(20000):
        g = graph()
        if g: seen.setdefault((g[0][0], *sorted(g[0][1:]), *g[1][:4]), g)
    jobs = list(enumerate(seen.values()))
    with ThreadPoolExecutor(12) as pool: got = [g for g in pool.map(build, jobs) if g]
    print(len(jobs), 'graphs', len(got), 'builds; too many, PL, average')
    for g in sorted(got)[:12]: print(*g)
