"""Two endless chains of tools/chain_floor.py that meet in one segment at the front, and a back: merge.py MOVES FILE.txt REPEAT BEFORE SEEDS OUT
The second chain is the first one after half or a quarter turn, at every place where their front segments lie near each other; the builder adds the tip, the back and BEFORE segments per chain. Lists the lightest."""
import itertools, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import chain, tip
from whole import named
TURNS = {'half': (lambda y, z: (-y, -z), [0, 1, 3, 2, 5, 4]), 'left': (lambda y, z: (-z, y), [0, 1, 4, 5, 3, 2]), 'right': (lambda y, z: (z, -y), [0, 1, 5, 4, 2, 3]), 'same': (lambda y, z: (y, z), [0, 1, 2, 3, 4, 5]),
    'flip y': (lambda y, z: (-y, z), [0, 1, 3, 2, 4, 5]), 'flip z': (lambda y, z: (y, -z), [0, 1, 2, 3, 5, 4]), 'swap': (lambda y, z: (z, y), [0, 1, 4, 5, 2, 3]), 'swap back': (lambda y, z: (-z, -y), [0, 1, 5, 4, 3, 2])}
moves, file, every, before, seeds, out = int(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:6]), sys.argv[6]; tmp = tempfile.mkdtemp(); n = sum(l.startswith('word') for l in open(file)); length = before + n
made, b, chains, last = tip.text(moves, length, 60); own = [l.split()[1] for l in made.splitlines() if l.startswith('word')]; c = len(own[0]); open(out + '.t', 'w').write(made)
have, rest = named(file, 0, before, length, every); first = next(s for s in range(length) if have[s]); w = [own[s] for s in chains[0][1:]]
turn = next(t for t in range(c) if all(not h or h.split()[1][-t:] + h.split()[1][:-t] == v for h, v in zip(have, w))) if have[first].split()[1] != w[first] else 0
late = lambda v: ''.join(v[(t + turn) % c] for t in range(c)); lines = [f'word {late(v)} slime' for v in own]
front = [tuple(map(int, l.split()[3:])) for l in rest if l.startswith('cell') and int(l.split()[1]) == length - 1]; mid = [round(sum(p[k] for p in front) / len(front)) for k in range(3)]
def put(line, how, d):
    lane, face = TURNS[how]; o = (0, 0) if d is None else [mid[k] + d[k] - lane(*mid[:2])[k] for k in (0, 1)]; dx = d[2] if d else 0; at = lambda y, z, x: (lane(y, z)[0] + o[0], lane(y, z)[1] + o[1], x + dx); listed = lambda x: x if x in '-*' else ','.join(str(line[int(s) + 1]) for s in x.split(',') if 0 <= int(s) < length) or '-'
    for l in rest:
        p = l.split(' ')
        if p[0] == 'cell':
            kind = p[2].split(':'); kind = kind[0] if len(kind) == 1 else f'{kind[0]}:{face[int(kind[1])]}'; yield ' '.join(['cell', str(line[int(p[1]) + 1]), kind, *map(str, at(*map(int, p[3:])))])
        elif p[0] == 'piston': yield ' '.join(['piston', str(line[int(p[1]) + 1]), *p[2:5], *map(str, at(*map(int, p[5:])))])
        else: yield ' '.join([p[0], p[1], str(int(p[2]) + dx * 0), *p[3:6], *map(listed, p[6:])])
def one(job):
    how, d, seed = job; name = f'{tmp}/{how}_{"_".join(map(str, d))}_{seed}'; text = '\n'.join([*lines, *put(chains[0], 'same', None), *put(chains[1], how, d)]); open(name + '.txt', 'w').write(text); best = None
    a, z = ({tuple(map(int, l.split()[3 if l.startswith('cell') else 5:])) for l in part if l[:2] in ('ce', 'pi')} for part in (put(chains[0], 'same', None), put(chains[1], how, d)))
    if a & z: return None
    if True:
        flyer = name + '.flyer'; said = subprocess.run([chain.EXE, 'build', '--timing', out + '.t', '--from', name + '.txt', '--steps', '1', '--builders', '1', '--seed', str(seed), '-o', flyer], capture_output=True, text=True).stdout; m = re.search(r'loads \[([\d, ]+)\]', said)
        if m: l = list(map(int, m[1].split(', '))); part = [l[s] for k in range(2) for s in chains[k][1 + before:]] + [l[last]]; best = ((sum(x > moves + 3 for x in part), sum(part)), flyer, how, d, [l[s] for s in chains[0][1:]], [l[s] for s in chains[1][1:]], l[last])
    return best
if __name__ == '__main__':
    R = range(-4, 5); jobs = [(how, (dy, dz, dx)) for how in os.environ.get('HOW', 'half,left,right').split(',') for dy, dz in itertools.product(R, R) for dx in (-1, 0, 1) if (dy, dz) != (0, 0)]
    if 'AT' in os.environ: jobs = [(jobs[0][0], tuple(map(int, os.environ['AT'].split(','))))]
    with ThreadPoolExecutor(12) as pool: got = sorted((r for r in pool.map(one, [(*j, seed) for j in jobs for seed in range(1, seeds + 1)]) if r), key=lambda r: r[0])
    print(len(got), 'of', len(jobs), 'places')
    for i, r in enumerate(got[:6]): print(r[0], r[2:]); os.replace(r[1], f'{out}_{i}.flyer')
