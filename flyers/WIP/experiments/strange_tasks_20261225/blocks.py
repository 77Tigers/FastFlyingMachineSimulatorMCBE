"""The same graphs with fewer kinds of blocks: what does each kind bring? blocks.py EXE STEPS SEEDS TIMING..  The estimate does not know about this at all, so it says the same every time. Prints per graph the PLs of the builds with all blocks, and without some."""
import os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(here, '..', 'joined_engines_20261225')); import screen
exe, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]); SETS = {'all': '', 'no observers': 'observer', 'only slime': 'honey', 'no rods': 'rod', 'only observers for power': 'redstone rod'}
def build(j):
    f, name, s = j; p = os.path.join(here, 'out', f"b_{os.path.basename(f).rsplit('.', 1)[0]}_{name.replace(' ', '_')}_{s}"); t = subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout.split('\n', 1)[1] if f.endswith('.flyer') else open(f).read()
    open(p + '.t', 'w').write((f'without {SETS[name]}\n' if SETS[name] else '') + t); said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', steps, '--seed', str(s), '-o', p + '.flyer'], capture_output=True, text=True); os.remove(p + '.t'); m = re.search(r'loads \[(.*?)\]', said.stdout); return [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said.stdout else (said.stdout + said.stderr).strip()[-90:]
with ThreadPoolExecutor(3) as pool:
    for f in sys.argv[4:]:
        got = {n: list(pool.map(build, [(f, n, s) for s in range(1, seeds + 1)])) for n in SETS}; line = []
        for n, L in got.items(): ok = [l for l in L if isinstance(l, list)]; line.append(f'{n}: ' + (f'{st.mean(map(screen.worth, ok)):.1f} (PL {min(map(max, ok))})' if ok else f'cannot be built: {L[0]}'))
        print(os.path.basename(f), '|', ' | '.join(line), flush=True)
