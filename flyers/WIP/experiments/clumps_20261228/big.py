"""A large clump of the tiling as a flyer: big.py EXE TILE PIECE LADDERSxLADDERSxLONG OUT STEPS SECONDS [PARTNERS]. So many ladders side by side, each LONG segments. Everybody gets movers from the clump, those of the tiling where they are there unless that costs too much, with few partners.
Built from nothing and from the blocks of the tiling, both at the same time."""
import json, os, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor; import clump, power
exe, tiles, piece, shape, out, steps, seconds = os.path.abspath(sys.argv[1]), *sys.argv[2:6], int(sys.argv[6]), float(sys.argv[7]); partners = int(sys.argv[8]) if len(sys.argv) > 8 else 2; A, B, L = map(int, shape.split('x'))
tile = json.loads([l for l in open(tiles) if l[0] == '{'][0]); tile['lamp'] = 3; lamps = [None if w == 'own' else w for w in power.which(exe, tile, piece)]; m, c = tile['moves'], tile['cycle']
push = next(p['by'] for p in tile['pistons'] if not p['pull']); side = next(p['by'] for p in tile['pistons'] if p['pull']); third = tile['steps'][-1]; vec = lambda s: (*s['to'], s['x'], s['lag']); P, S, T = map(vec, (push, side, third)); high = lambda v: v[2] - v[3] * m / c
def norm(y, z, x, t): return y, z, x - m * (t // c), t % c
def level(v): k = round(-high(v) / high(P)); return tuple(a + k * b for a, b in zip(v, P))  # beside the first one, not in front of it
U, V = level(S), level(T); sites = sorted({norm(*(a * u + b * v - i * p for u, v, p in zip(U, V, P))) for a in range(A) for b in range(B) for i in range(L)}); print(len(sites), 'segments; beside each other', U, V, flush=True)
r = clump.solve(tile, lamps, len(sites), 13, 4, 7, seconds, 14, fixed=set(sites), free=set(sites), partners=partners, sites=sites)
print({k: r[k] for k in ('status', 'over', 'bound', 'glue', 'pulls', 'own') if k in r}, flush=True)
if 'text' in r:
    import collections; near = collections.defaultdict(set); [(near[v].add(s), near[s].add(v)) for v, _, _, s, *_ in r['made']]; print('partners', sorted(map(len, near.values()))); open(out + '.t', 'w').write(r['text'])
    try: open(out + '.txt', 'w').write(clump.cut(tile, piece, r['places'])); starts = [[], ['--from', out + '.txt']]
    except StopIteration: print('the piece is too small'); starts = [[]]
    def build(start):
        t = time.time(); name = out + ('_tiling' if start else '_nothing') + '.flyer'; said = subprocess.run([exe, 'build', '--timing', out + '.t', '--steps', str(steps), '--builders', '8', '-o', name, *start], capture_output=True, text=True); return f'{name} {time.time() - t:.0f} s: {said.stdout[:900]} {said.stderr[-200:]}'
    with ThreadPoolExecutor(2) as pool: [print(x, flush=True) for x in pool.map(build, starts)]
