"""Who shares a power block in good flyers? sharing.py EXE FLYER..: the sizes of the groups, what their pistons have in common, how far apart they are, and how many pistons COULD share (two places where a block that one needs would power both)."""
import collections, itertools, os, re, subprocess, sys
exe = os.path.abspath(sys.argv[1]); size, kinds, apart, offs, half = (collections.Counter() for _ in range(5)); blocks = pistons = 0
for path in sys.argv[2:]:
    out = subprocess.run([exe, 'pistons', path], capture_output=True, text=True).stdout; P = []
    for line in out.splitlines():
        if m := re.match(r'(push|pull) (\d+) at \((-?\d+), (-?\d+)\) x (-?\d+)', line): P.append(dict(kind=m[1], to=m[2], at=tuple(map(int, m.groups()[2:])), power=[], fire=None, by=None))
        elif line.startswith('redstone block'): P.append(dict(power=[], skip=1))
        elif (m := re.match(r'\s+fires (\d+) .* carry (.*) wait', line)) and P[-1].get('fire', 1) is None: P[-1]['fire'] = int(m[1]); P[-1]['by'] = m[2]
        elif m := re.match(r'\s+(\w+\(.*?\)) at (\(.*?\)) x (-?\d+), .* fires true', line): P[-1]['power'].append((m[1], m[2], m[3]))
    P = [p for p in P if p['power']]; groups = collections.defaultdict(list)
    for p in P: groups[p['power'][0]].append(p)
    # A piston beside two power blocks counts for the larger group.
    full = collections.Counter(b for p in P for b in p['power']); groups = collections.defaultdict(list)
    for p in P: groups[max(p['power'], key=lambda b: (full[b], b))].append(p)
    pistons += len(P); blocks += len(groups)
    for g in groups.values():
        size[len(g)] += len(g)
        for p, q in itertools.combinations(g, 2):
            d = [abs(a - b) for a, b in zip(p['at'], q['at'])]; apart[d[0] + d[1], d[2]] += 1
            kinds['same segment moved' if p['to'] == q['to'] else 'other segment moved', 'fire together' if p['fire'] == q['fire'] else 'fire at other times'] += 1
pc = lambda c: ', '.join(f'{k}: {100 * v / sum(c.values()):.0f}%' for k, v in c.most_common(10))
print(f'{len(sys.argv) - 2} flyers, {pistons} pistons, {pistons / blocks:.2f} per power block\npistons in groups of ', pc(size), '\npairs that share: ', pc(kinds), '\nhow far apart (across, along): ', pc(apart))
