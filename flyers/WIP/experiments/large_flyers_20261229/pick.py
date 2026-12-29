"""Growing with a choice: pick.py EXE FLYER FROM TO STEPS SEEDS JOBS: of the pieces with FROM real segments of seed_only.py (40,000 steps) the lightest and the middle one go on to TO segments, with the old ones free or `fixed`."""
import concurrent.futures, glob, os, sys
arg = sys.argv; a, b, steps, seeds, jobs = map(int, arg[3:8]); sys.argv = [arg[0], arg[1], arg[2], arg[3], '1', '1', '1', '1']; sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import crystal; from crystal import next_step, graphs
import subprocess
text, names = crystal.piece(crystal.order[:a]); level = lambda l: round(next_step.level(l), 2); found = []
for f in glob.glob(f'{crystal.out}/seed_{a}_40000_*.txt'):
    with open(f + '.t', 'w') as t: t.write(text)
    l = graphs.loads_in(subprocess.run([crystal.exe, 'build', '--timing', f + '.t', '--from', f, '--steps', '1', '--builders', '1', '-o', f + '.x.txt'], capture_output=True, text=True).stdout)
    if l: found.append((level(l[:a]), f))
found = sorted((y, f) for y, f in found if '.x' not in f); text, names = crystal.piece(crystal.order[:b])
with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
    for y, f in found[:2] + found[len(found) // 2:len(found) // 2 + 1]:
        for how in ('free', 'fixed'):
            t = text + (''.join(f'fixed {i}\n' for i in range(a)) if how == 'fixed' else '')
            some = [l for l, _ in pool.map(lambda s: crystal.run(t, steps, s // 2 * 8 + 2 + s % 2, f'{crystal.out}/pick_{b}_{how}_{y}_{s}', f), range(seeds)) if l]
            if not some: print('from', y, how, 'nothing'); continue
            print(f'from {y}, old ones {how}: {b} segments', sorted(level(l[:b]) for l in some), '| the old ones in the lightest', level(min(some, key=lambda l: level(l[:b]))[:a]), flush=True)
