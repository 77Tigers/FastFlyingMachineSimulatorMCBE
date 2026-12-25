"""Who can power the pistons of a timing, without a relay: power.py EXE TIMING NAMES..   One line per kind of piston: which move(s), who brings it, the glue it needs on the bringer, and the sources (* redstone, ' observer, g: that block must be glue's neighbour)."""
import sys, re, subprocess
exe, f, *names = sys.argv[1:]; t = subprocess.run([exe, 'spots', f], capture_output=True, text=True).stdout.splitlines(); names = names or re.findall(r'segment (\d+), moves', '\n'.join(t)); seg = None; ids = {}
for i, l in enumerate(t):
    if m := re.match(r'segment (\d+), moves', l): seg = int(m[1])
    elif m := re.match(r'  \d+ \{([\d, ]+)\}: \[(.*)\]', l): ids |= {q: (seg, [int(x) // 2 for x in m[1].split(', ')]) for q in m[2].split(', ')}
    elif m := re.match(r'(\d+): (push|pull) (\d+) fires ([\d or]+), contact (-?\d+), covers (.*)', l):
        by = ['+'.join(names[int(a)] + ('' if s == 'true' else '~') + f'{d}' for a, s, d in re.findall(r'segment: (\d+), side: (\w+), dx: (-?\d+)', c)) for c in m[6].split('], [')]
        feeds = {}
        for on, direct, glue, s, side, dx, relay in re.findall(r'on: (\w+), direct: (\w+), glue: (\w+), near: Near \{ segment: (\d+), side: (\w+), dx: (-?\d+) \}, relay: (\w+)', t[i + 1]):
            k = names[int(s)] + {'Still': '*', 'Pulse': "'"}[on] + ('r' if relay != 'None' else ''); feeds[k] = feeds.get(k, 0) + 1
        print(f"{names[ids[m[1]][0]] if m[1] in ids else '?'} {m[2]} moves {ids.get(m[1], (0, '?'))[1]} fires {m[4]}: glue {' or '.join(by)}; power {' '.join(sorted(feeds))}")
