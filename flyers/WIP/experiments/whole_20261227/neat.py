"""The idea of the user as he meant it: copies of the best chain are laid out side by side first, and only the back is built. neat.py CHAIN.txt MOVES LENGTH FAR TRIES STEPS SEED
CHAIN.txt: an endless chain of tools/chain_floor.py (--out). Two copies, the second one straight or half a turn, at random places near the first, and any of the segments in step. As in copies.py the last segment of each is only pulled, by segments at most FAR places from the back, nobody gives more than one move too many.
Only the first FAR + 1 segments of each copy are worked on; the others stay as they are and may not get heavier. All tries: out/neat.jsonl."""
import collections, itertools, json, os, random, re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'middle_20261227'))
from grow import EXE; import chain; from whole import named
LAB = EXE.replace('lab15', 'lab16'); TURN = {'same': (lambda y, z: (y, z), [0, 1, 2, 3, 4, 5]), 'half': (lambda y, z: (-y, -z), [0, 1, 3, 2, 5, 4])}
def setup(file, L):
    n = sum(l.startswith('word') for l in open(file)); words, text = named(file, 0, 0, n, 1); return [w or None for w in words], [l.split(' ') for l in text]
def layout(words, text, L, first, how, d):
    """(words, lines) of the two copies: segments 0..L-1 are the first copy, L..2L-1 the second, which begins `first` places further on."""
    out = []; w = []
    for k, f, (lane, face), (dy, dz, dx) in ((0, 0, TURN['same'], (0, 0, 0)), (1, first, TURN[how], d)):
        new = lambda s: k * L + int(s) - f if 0 <= int(s) - f < L else None; at = lambda p: [str(v + e) for v, e in zip((*lane(int(p[0]), int(p[1])), int(p[2])), (dy, dz, dx))]; on = False; w += words[f:f + L]
        listed = lambda x: x if x in '-*' else ','.join(str(new(s)) for s in x.split(',') if new(s) is not None) or '-'
        for p in text:
            if p[0] == 'cell':
                if new(p[1]) is None: continue
                kind = p[2].split(':'); out.append(' '.join(['cell', str(new(p[1])), kind[0] if len(kind) == 1 else f'{kind[0]}:{face[int(kind[1])]}', *at(p[3:])]))
            elif p[0] == 'piston':
                on = new(p[1]) is not None and int(p[1]) - f > 0  # nobody pushes the last one
                if on: out.append(' '.join(['piston', str(new(p[1])), *p[2:5], *at(p[5:])]))
            elif on: out.append(' '.join([*p[:6], *map(listed, p[6:])]))
    return w, out
def graphs(words, m, L, first, far):
    """All ways to pull the two last segments."""
    on = [[t for t, x in enumerate(w.split()[1]) if x == '1'] for w in words]; c = len(words[0].split()[1]); begin = [next(t for t in o if (t - 2) % c not in o) for o in on]; near = [k * L + i for k in (0, 1) for i in range(min(far + 1, L))]; can = [[s for s in near if s != v and (begin[s] - begin[v]) % c == 2 * (i + 1)] for v in (0, L) for i in range(m)]
    for way in itertools.product(*can):
        if max(collections.Counter(way).values()) > 1 or not (any(s >= L for s in way[:m]) or any(s < L for s in way[m:])): continue
        yield '\n'.join([' '.join(w.split()[:2]) for w in words] + [f'arrow {k * L + i} push {k * L + i - 1} {m}' for k in (0, 1) for i in range(1, L)] + [f'arrow {v} pull {s} 1' for v, w in ((0, way[:m]), (L, way[m:])) for s in w]) + '\n'
if __name__ == '__main__':
    file, m, L, far, tries, steps, seed = sys.argv[1], *map(int, sys.argv[2:8]); words, text = setup(file, L); rnd = random.Random(seed); period = len(words[0].split()[1]) // 2; os.makedirs(HERE + '/out/neat', exist_ok=True)
    def one(job):
        i, first, how, d, g = job; f = f'{HERE}/out/neat/{m}_{L}_{seed}_{i}'; w, lines = layout(words, text, L, first, how, d); used = [{tuple(p[3 if p[0] == 'cell' else 5:]) for p in (l.split(' ') for l in lines) if p[0] in ('cell', 'piston') and int(p[1]) // L == k} for k in (0, 1)]
        if used[0] & used[1]: return None
        open(f + '.t', 'w').write(g); open(f + '.txt', 'w').write('\n'.join([*w, *lines])); field = ','.join('1' if s % L <= far else '0' for s in range(2 * L))
        said = subprocess.run([LAB, 'lab', f + '.t', f + '.txt', '--phases', f'{steps}:0.1:0:{field}', '--hold', str(HOLD), '--seed', '1', '-o', f + '.flyer'], capture_output=True, text=True)
        return dict(file=f, first=first, how=how, at=d, steps=steps, loads=json.loads(said.stdout)['best'] if said.stdout.startswith('{') else None, why=said.stderr[-200:])
    HOLD = os.environ.get('HOLD', str({2: 6, 3: 8, 4: 10}[m])); jobs = []; every = {f: list(graphs(words[:L] + words[f:f + L], m, L, f, far)) for f in range(period)}; print('graphs', {f: len(g) for f, g in every.items()})
    while len(jobs) < tries:
        f = rnd.randrange(period)
        if every[f]: jobs.append((len(jobs), f, rnd.choice(list(TURN)), (rnd.randint(-5, 5), rnd.randint(-5, 5), rnd.randint(-4, 4)), rnd.choice(every[f])))
    with ThreadPoolExecutor(8) as pool: got = [r for r in pool.map(one, jobs) if r]
    open(HERE + '/out/neat.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); ok = [r for r in got if r['loads']]; print(len(jobs), 'places,', len(got), 'without overlap,', len(ok), 'built'); [print(r['why']) for r in got[:2] if not r['loads']]
    print('PLs', sorted(collections.Counter(max(r['loads']) for r in ok).items()))
    for r in sorted(ok, key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))))[:5]: print(os.path.basename(r['file']), r['how'], r['first'], r['at'], 'PL', max(r['loads']), r['loads'][:L], r['loads'][L:], flush=True)
