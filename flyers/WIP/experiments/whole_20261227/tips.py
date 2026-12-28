"""A front at PL5 that needs nothing from the back: two copies of the exact chain (8 or 9 segments, the middle of FLYER) at random places, the builder makes the tip, the first HOT segments of each chain and the back (the last two push each other): tips.py FLYER TRIES STEPS HOT SEED
Counts the pistons near the tip that have no power once the back is gone (`alone`), and the loads of the front half. Everything in out/tips.jsonl.
STRAIGHT=1: the tip is the next segment of the first chain, and only the second chain has to bend."""
import random, sys, collections; from concurrent.futures import ThreadPoolExecutor; from pieces import *
def dead(p, keep, f):
    """(pistons without power, loads by name) of the piece when only the segments in `keep` are there; the ones at its open end do not count."""
    q = only(p, keep); open(f + '.txt', 'w').write(text(q)); r = subprocess.run([EXE, 'arrange', '-', f + '.txt', f + '.flyer'], capture_output=True, text=True).stdout.splitlines()
    if not r or not r[0].startswith('loads'): return None
    end = max(s[1] for s in keep); bad = [q['pistons'][int(x.split()[1])][0]['victim'] for x in r if x.startswith('      piston') and x.split()[1].isdigit()]; return [b for b in bad if b[1] < end - 1], dict(zip(q['segments'], eval(r[0][6:])))
def own(flyer, p):
    """The flyer that was built from the timing of p, with the names of p: segments keep their order in what `lab` writes."""
    w = json.loads(subprocess.run([EXE, 'world', flyer], capture_output=True, text=True).stdout); return w
if __name__ == '__main__':
    flyer, tries, steps, hot, seed = sys.argv[1], *map(int, sys.argv[2:6]); rnd = random.Random(seed); src = pair(flyer); LAB = os.path.join(ROOT, 'target', 'release', 'gc-lab16.exe'); os.makedirs('out/tips', exist_ok=True)
    straight = 'STRAIGHT' in os.environ; chain = lambda n, first=1: moved(only(src, {(0, i + 3) for i in range(first, n + 1)}), 'same', 0, 0, 0, 0, lambda s: (0, s[1] - 3))
    def one(j):
        i, turn, at = j; a, b = chain(9, 0 if straight else 1), chain(8); b = moved(b, turn, *at, 0, lambda s: (1, s[1])); 
        if overlap(a, b): return None
        p = join(a, b)
        if not straight: on = p['segments'][0, 1][0]; p['segments'][0, 0] = (sorted((t + 4) % 8 for t in on), True)
        f = f'out/tips/{seed}_{i}'
        arrows = [((k, l), 'push', (k, l + 1), 1) for k, n in ((0, 9), (1, 8)) for l in range(1, n)] + [((k, l + 1), 'pull', (k, l), 1) for k, n in ((0, 9), (1, 8)) for l in range(1, n)] + [((0, 0), 'push', (k, 1), 1) for k in (0, 1)] + [((k, 1), 'pull', (0, 0), 1) for k in (0, 1)] + [((0, 9), 'push', (1, 8), 1), ((1, 8), 'push', (0, 9), 1)]
        front = {s for s in p['segments'] if s[1] <= (hot if s[0] or not straight else 1)}; back = {(0, 9), (0, 8), (1, 8), (1, 7)}; field = ','.join('1' if s in front or s in back else '0' for s in p['segments'])
        open(f + '.t', 'w').write(timing(p, arrows)); open(f + '.txt', 'w').write(text(p)); r = subprocess.run([LAB, 'lab', f + '.t', f + '.txt', '--phases', f'{steps}:0.1:0:{field}', '--hold', '5', '--seed', '1', '-o', f + '.flyer'], capture_output=True, text=True)
        if not r.stdout.startswith('{'): return dict(i=i, why=r.stderr[-200:], loads=None)
        l = dict(zip(p['segments'], json.loads(r.stdout)['best'])); return dict(i=i, seed=seed, src=flyer, turn=turn, at=at, steps=steps, front=[l[0, 0]] + [l[k, i] for i in range(1, 7) for k in (0, 1)], loads=list(l.values()))
    jobs = [(i, rnd.choice(list(TURN)), (0, 0, 0)) for i in range(tries)]; a = chain(9); ends = [c[2:] for c in a['cells'] if c[0] == (0, 1)][0]; todo = []
    for i, turn, _ in jobs:
        b = moved(chain(8), turn, 0, 0, 0, 0, lambda s: s); e = [c[2:] for c in b['cells'] if c[0] == (0, 1)][0]; d = [rnd.randint(-4, 4), rnd.randint(-4, 4), rnd.randint(-2, 2)]; todo.append((i, turn, tuple(int(x - y + z) for x, y, z in zip(ends, e, d))))
    with ThreadPoolExecutor(8) as pool: got = [r for r in pool.map(one, todo) if r]
    open('out/tips.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); ok = [r for r in got if r['loads']]; print(len(got), 'without overlap', len(ok), 'built'); [print(r['why']) for r in got if not r['loads']][:2]
    print('highest load of tip and 6 segments per chain:', sorted(collections.Counter(max(r['front']) for r in ok).items()))
    for r in sorted(ok, key=lambda r: (max(r['front']), r['front'].count(max(r['front']))))[:6]: print(r['i'], r['turn'], r['at'], 'front', r['front'], 'all', max(r['loads']))
