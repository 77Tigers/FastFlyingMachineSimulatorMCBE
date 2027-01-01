"""The user's two chains with a coin at both ends, going up, for every way to share out the moves: variants.py LEVELS PATIENCE JOBS [--apart] [--chance]
Each level (two segments that move alike) is pushed 1 or 2 times from behind and pulled the other time from in front (to be pulled twice fits no piston). --apart: both chains on their own. Builds each with `graph-construct build`, keeps the flyers in out/variants."""
import os, sys, itertools, subprocess, re, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; OUT = HERE / 'out/variants'; OUT.mkdir(parents=True, exist_ok=True)
levels, patience, jobs = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
EXE = os.environ.get('EXE', 'target/release/graph-construct.exe')
CHANCE = '--chance' in sys.argv  # the pushers of the front segment take turns by chance, whoever brings them
X, Y = '10100000', '00001010'

def timing(pushes):  # of both chains
    name = lambda k, side: 0 if k == 0 else 2 * levels + 1 if k > levels else 2 * k - 1 + side
    out = ['up'] + [f'word {(X, Y)[k % 2]}' for k in range(levels + 2) for _ in range(1 if k in (0, levels + 1) else 2)]
    if CHANCE: out.append(f'dot {name(levels, 0)} {name(levels, 1)}')
    out += [f'arrow 0 pull {name(1, s)} 1' for s in (0, 1)] + ([f'arrow {2 * levels + 1} push {2 * levels + 2} 2'] if CHANCE else [f'arrow {2 * levels + 1} push {name(levels, s)} 1' for s in (0, 1)])
    for s, chain in enumerate(pushes):
        for k, n in enumerate(chain, 1):
            if n: out.append(f'arrow {name(k, s)} push {name(k - 1, s)} {n}')
            if n < 2: out.append(f'arrow {name(k, s)} pull {name(k + 1, s)} {2 - n}')
    return '\n'.join(out) + '\n'

def build(pushes):
    name = OUT / f"{'c' * CHANCE}{levels}_{'_'.join(''.join(map(str, chain)) for chain in pushes)}"; name.with_suffix('.t').write_text(timing(pushes))
    r = subprocess.run([str(ROOT / EXE), 'build', '--timing', f'{name}.t', '--patience', patience, '--seed', '1', '-o', f'{name}.flyer'], capture_output=True, text=True)
    loads = re.search(r'loads \[(.*?)\]', r.stdout + r.stderr); loads = list(map(int, loads[1].split(','))) if loads else None
    return loads and max(loads), loads, pushes, '' if loads else (r.stdout + r.stderr).strip()[:90]

if __name__ == '__main__':
    began = time.time(); chains = list(itertools.product((1, 2), repeat=levels)); ways = list(itertools.combinations(chains, 2)) if '--apart' in sys.argv else [(one, one) for one in chains]
    ways = [both for both in ways if both[0][0] == both[1][0] == 1 or levels < 2]  # pushed twice by the one at the back: 9 in every case
    with ThreadPoolExecutor(jobs) as pool:
        for one in pool.map(build, ways): print(*one, flush=True)
    print(f'{time.time() - began:.0f} s')
