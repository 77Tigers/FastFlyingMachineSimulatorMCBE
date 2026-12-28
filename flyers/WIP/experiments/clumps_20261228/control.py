"""Does the builder keep a piece of the tiling as it is, and does it find it by itself? control.py EXE TILES PIECE SIZE OUT STEPS: the SIZE places with the most neighbours; what comes from outside is `given`. Prints the loads of the segments whose whole
neighbourhood is there: those should be at the PL of the tiling."""
import json, os, subprocess, sys; import clump
exe, tiles, piece, size, out, steps = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6])
tile = json.loads([l for l in open(tiles) if l[0] == '{'][0]); sites = clump.places(tile, 4)
ways = {(p['pull'], *p['by']['to'], p['by']['x'], p['by']['lag']): p for p in tile['pistons']}; c, m = tile['cycle'], tile['moves']
def step(v, u):
    lag, x = u[3] - v[3], u[2] - v[2]
    return (u[0] - v[0], u[1] - v[1], *((x + m, lag + c) if lag < 0 else (x, lag)))
arrows = [(i, w[0], j) for i, v in enumerate(sites) for j, u in enumerate(sites) if i != j for w in ways if step(v, u) == w[1:]]
got = [sites.index((0, 0, 0, 0))]
while len(got) < size: got.append(max((k for k in range(len(sites)) if k not in got), key=lambda k: (sum((i == k and j in got) or (j == k and i in got) for i, _, j in arrows), -sum(map(abs, sites[k][:2])))))
n = {i: a for a, i in enumerate(got)}; word = tile['word']; words = [word[-sites[i][3]:] + word[:-sites[i][3]] if sites[i][3] else word for i in got]
count = lambda pull, u: sum((p['pull'], *p['by']['to'], p['by']['x'], p['by']['lag']) == (pull, *u) for p in tile['pistons'])
text = ''.join(f'word {w}\n' for w in words); whole = []
for i in got:
    here = [(pull, j) for v, pull, j in arrows if v == i and j in n]; moves = 0; said_ = ''
    for pull, j in here: k = count(pull, step(sites[i], sites[j])); moves += k; said_ += f"arrow {n[i]} {'pull' if pull else 'push'} {n[j]} {k}\n"
    if moves < m: text += f'given {n[i]}\n'
    else: whole.append(n[i]); text += said_
open(out + '.t', 'w').write(text); open(out + '.txt', 'w').write(clump.cut(tile, piece, [sites[i] for i in got]))
for start in ([],)[len(sys.argv) > 7:] + (['--from', out + '.txt'],):
    for seed in '12':
        said = subprocess.run([exe, 'build', '--timing', out + '.t', '--steps', str(steps), '--seed', seed, '--builders', '4', *start], capture_output=True, text=True, timeout=100); at = said.stdout.find('loads [')
        if at < 0: print(said.stdout[-300:], said.stderr[-300:]); continue
        loads = [int(x) for x in said.stdout[at + 7:said.stdout.index(']', at)].split(',')]; print('from the tiling' if start else 'from nothing', 'whole ones:', [loads[k] for k in whole], 'all:', loads)
