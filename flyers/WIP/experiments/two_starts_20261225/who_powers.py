"""Who powers what in built flyers? who_powers.py EXE NAMES FLYER..   NAMES: the segments, with commas. Over all flyers: per segment its blocks (glue, power, pistons), and per victim and kind which segments power it (pistons per flyer).
Then, per segment, how many different ticks its power fires pistons at."""
import sys, re, subprocess, collections
exe, names, *files = sys.argv[1:]; names = names.split(','); by = collections.Counter(); turns = collections.defaultdict(list); load = collections.defaultdict(list)
for f in files:
    t = subprocess.run([exe, 'pistons', f], capture_output=True, text=True).stdout; at = collections.defaultdict(set)
    for s, g, p, q in re.findall(r'segment (\d+): load \d+ = (\d+) glue \+ (\d+) power \+ (\d+) pistons', t): load[names[int(s)]].append((int(g), int(p), int(q)))
    for block in re.split(r'\n(?=push|pull)', t)[1:]:
        kind, v = re.match(r'(push|pull) (\d+)', block).groups(); fires = re.findall(r'fires (\d+) contact', block); src = {int(s) for s in re.findall(r'(?:Power|Point)\((\d+), \w+\) \w+ -?\d+ carries \{.*?\} fires true', block)}
        for s in src: at[s] |= set(fires)
        by[names[int(v)], kind, '/'.join(sorted(names[s] for s in src)) or '?'] += 1
    for s, n in enumerate(names): turns[n].append(len(at[s]))
n = len(files); print('blocks ', '  '.join(f'{s} ' + '+'.join(f'{sum(x[i] for x in l) / n:.1f}' for i in range(3)) for s, l in load.items())); print('ticks at which its power fires:', '  '.join(f'{s} {sum(l) / n:.1f}' for s, l in turns.items()))
for v in names: print('  ', v, ' '.join(f'{k}:{s} {c / n:.1f}' for (w, k, s), c in sorted(by.items(), key=lambda x: -x[1]) if w == v and c / n >= .2))
