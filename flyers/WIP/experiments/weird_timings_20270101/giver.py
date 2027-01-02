"""The other half of root.py: how light can a segment be that is moved from outside and makes all moves of one other? That one may be as heavy as it likes (`extra` on the mover). usage: python giver.py N.."""
import os, re, subprocess, sys
EXE = os.environ.get('EXE') or '../../../../target/release/graph-construct.exe'
def turn(w, d): d %= len(w); return w[-d:] + w[:-d] if d else w
for n in map(int, sys.argv[1:]):
    w = '10' * n + '0000'; c = len(w); best = None
    for d in range(2, c, 2):
        for kind in ('push', 'pull'):
            text = f'word {w}\nword {turn(w, d)}\narrow 0 {kind} 1\ngiven 1\nextra 1 20\nwithout observer rod stone terracotta\n'
            p = subprocess.run([EXE, 'build', '--steps', '6000', '--builders', '1', '--seed', '1'], input=text, capture_output=True, text=True).stdout; m = re.search(r'loads \[(\d+), (\d+)\]', p)
            if m and (best is None or int(m[2]) < best[0]): best = (int(m[2]), int(m[1]), kind, d)
    print(f'n = {n}: the mover weighs {best[0]} (the other one {best[1]}), {best[2]}, starts {best[3]} ticks later; 2n - 1 = {2 * n - 1}', flush=True)
