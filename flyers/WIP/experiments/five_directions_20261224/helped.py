"""The front helps a core: helped.py CORE.flyer OUT SECONDS STEPS SEEDS LENGTH STARTS [KEEP]   Hangs chains of LENGTH segments on STARTS segments of a core (each segment pushed four times by the
one before it), lets the start of every chain also move any segment of the core, and lets the builder choose who makes which move. Prints the loads, core first."""
import sys, os, re, subprocess, time, itertools, random
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
core, out, seconds, steps, seeds, length, starts = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:8])
os.makedirs(out, exist_ok=True); end = time.time() + seconds
text = subprocess.run([exe, 'timing', core], capture_output=True, text=True).stdout; words = re.findall(r'^word (\d+)', text, re.M); n = len(words); m = words[0].count('1')
own = [a.rsplit(' ', 1)[0] for a in re.findall(r'^arrow .*$', text, re.M)]
later = lambda w, t: w[-t:] + w[:-t] if t else w
plain = later('10' * m + '00' * (len(words[0]) // 2 - m), 0)
def graph(on):
    ws, arrows = list(words), list(own)
    for x, phase in on:
        first = len(ws)
        for k in range(length):
            ws.append(later(plain, (phase - 4 * k) % len(plain))); arrows.append(f'arrow {first + k} push {x if k == 0 else first + k - 1} {m}')
        arrows += [f'arrow {v} {kind} {first}' for v in range(n) for kind in ('push', 'pull')]
    return '\n'.join(['word ' + w for w in ws] + arrows) + '\n'
def build(job):
    name, t, seed = job
    if time.time() > end: return 999, 999, name, seed, 'no time'
    p = f'{out}/{name}_{seed}'; open(p + '.t', 'w').write(t)
    said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); said = (said.stdout or said.stderr).strip()
    pl = re.search(r'PL (\d+), loads \[(.*?)\]', said)
    if not pl: return 999, 999, name, seed, said[:150]
    loads = list(map(int, pl[2].split(', '))); return int(pl[1]), sum(max(0, l - 14) for l in loads), name, seed, loads[:n], loads[n:]
places = [(x, p) for x in range(n) for p in range(0, len(plain), 2)]
# a chain can only start where the core can push all four moves of it: the builder says so quickly
def can(place):
    p = f'{out}/try_{place[0]}_{place[1]}.t'; open(p, 'w').write(graph([place])); said = subprocess.run([exe, 'build', '--timing', p, '--steps', '1', '-o', p + '.flyer'], capture_output=True, text=True); return 'cannot be built' not in said.stdout + said.stderr
with ThreadPoolExecutor(12) as pool:
    places = [p for p, ok in zip(places, pool.map(can, places)) if ok]; print(len(places), 'places for a chain:', places, flush=True)
    sets = list(itertools.combinations(places, starts)); random.Random(1).shuffle(sets)
    jobs = [('_'.join(f'{x}at{p}' for x, p in on), graph(on), seed) for seed in range(1, seeds + 1) for on in sets]
    got = sorted(pool.map(build, jobs), key=lambda g: g[:2])
print(len(got), 'graphs'); [print(*g) for g in got[:15]]
