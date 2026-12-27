"""One exact chain with an end of its own: single.py FLYER STEPS HOT SEEDS [FRONT_EXTRA]
The foremost segment is pushed for both moves by the second one, which then carries 3 pistons, but the foremost carries only one, and has room for the power (idea of the user: ends have room, one redstone block can power several pistons). At the back the last segment is pushed for its first move by the one in front of it."""
import sys; from concurrent.futures import ThreadPoolExecutor; from pieces import *
flyer, steps, hot, seeds = sys.argv[1], *map(int, sys.argv[2:5]); more = int(sys.argv[5]) if len(sys.argv) > 5 else 0; LAB = os.path.join(ROOT, 'target', 'release', 'gc-lab16.exe'); src = pair(flyer); n = 9
def one(j):
    first, seed = j; p = moved(only(src, {(0, i + first) for i in range(n)}), 'same', 0, 0, 0, 0, lambda s: (0, s[1] - first)); f = f'out/single_{first}'
    arrows = [((0, i), 'push', (0, i + 1), 2 if i == 0 else 1) for i in range(n - 1)] + [((0, i + 1), 'pull', (0, i), 1) for i in range(n - 1)] + [((0, n - 1), 'push', (0, n - 2), 1)]
    open(f + '.t', 'w').write(timing(p, arrows) + ''.join(f'extra {i} {more}\n' for i, s in enumerate(p['segments']) if s[1] < 5 and more)); open(f + '.txt', 'w').write(text(p)); field = ','.join('1' if s[1] < hot or s[1] >= n - 3 else '0' for s in p['segments'])
    r = subprocess.run([LAB, 'lab', f + '.t', f + '.txt', '--phases', f'{steps}:0.1:0:{field}', '--seed', str(seed), '-o', f'{f}_{steps}_{seed}.flyer'], capture_output=True, text=True)
    if not r.stdout.startswith('{'): return print(r.stderr[-200:])
    l = dict(zip(p['segments'], json.loads(r.stdout)['best'])); return [l[0, i] - more * (i < 5) for i in range(n)], first, seed
with ThreadPoolExecutor(8) as pool: got = [r for r in pool.map(one, [(f, s) for s in range(1, seeds + 1) for f in (3, 4, 5, 6)]) if r]
for l, f, s in sorted(got, key=lambda r: (max(r[0][:5]), sum(r[0][:5])))[:8]: print('front to back', l, 'begins at', f, 'seed', s)
