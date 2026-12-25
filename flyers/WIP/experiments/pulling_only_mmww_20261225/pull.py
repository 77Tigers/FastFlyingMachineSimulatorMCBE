"""A flyer of mmww segments (2 moves in 8 ticks, 2.5 bps) that has only sticky pistons that pull: pull.py EXE STEPS SEEDS STARTS..   STARTS: when the segments start, like 0,2,4,6. Any segment may pull any other one."""
import collections, os, re, subprocess, sys
exe, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]); word = lambda s: ''.join('1' if (t - s) % 8 in (0, 2) else '0' for t in range(8)); here = os.path.dirname(os.path.abspath(__file__))
for starts in sys.argv[4:]:
    s = [int(x) for x in starts.split(',')]; free = subprocess.run([exe, 'free', *map(word, s)], capture_output=True, text=True).stdout; text = 'without piston\n' + '\n'.join(l for l in free.splitlines() if ' push ' not in l) + '\n'; out = []
    f = os.path.join(here, 'out', 't.txt'); open(f, 'w').write(text)
    for k in range(1, seeds + 1):
        path = os.path.join(here, 'out', starts.replace(',', '_') + f'_{k}.flyer'); said = subprocess.run([exe, 'build', '--timing', f, '--steps', steps, '--seed', str(k), '-o', path], capture_output=True, text=True); m = re.search(r'loads \[(.*?)\]', said.stdout)
        if m and '(0 problems)' in said.stdout: l = sorted(map(int, m[1].split(',')), reverse=True); out.append((l[0], l, os.path.basename(path)))
        elif k == 1: print(starts, 'not built:', (said.stdout + said.stderr).strip()[-160:])
    if out: print(starts, 'PL', sorted(x[0] for x in out), 'best', min(out), flush=True)
