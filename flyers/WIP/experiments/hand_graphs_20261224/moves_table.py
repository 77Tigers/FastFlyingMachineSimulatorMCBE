"""Which moves (slots of 2 ticks) of a segment another segment can pull or push, one piston per move, for the words of 3.33 bps (A mmmmww,
K mmmwmw, G mmwmmw) or of 3 bps (B mmmww, C mmwmw).   moves_table.py EXE [3.33|3]    EXE = graph-construct."""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
base = {'B': (0, 1, 2), 'C': (0, 1, 3)} if sys.argv[2:] == ['3'] else {'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4)}
slots = 5 if 'B' in base else 6
names = [f'{b}{k}' for b in base for k in range(3 if b == 'G' else slots)]
word = lambda n: ''.join('10' if (s - int(n[1:])) % slots in base[n[0]] else '00' for s in range(slots))
def table(pair):
    out = {'push': {}, 'pull': {}}
    for l in subprocess.run([sys.argv[1], 'behaviours', word(pair[0]), word(pair[1])], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'0 +(\d+) (push|pull): fires.*moves', l)
        if m: out[m[2]].setdefault(int(m[1]) // 2, []).append('shoves' in l)
    return {k: ' '.join(f'{s}' + ('' if not all(v) else '~') for s, v in sorted(d.items())) for k, d in out.items()}
pairs = [(v, x) for v in [b + '0' for b in base] for x in names]
with ThreadPoolExecutor(8) as p: got = dict(zip(pairs, p.map(table, pairs)))
for v in [b + '0' for b in base]:
    print(f'{v}: moves in slots {base[v[0]]}   (~ = only with shoving)')
    for x in names:
        r = got[v, x]
        if r['push'] or r['pull']: print(f"   by {x}   push {r['push']:10} pull {r['pull']}")
