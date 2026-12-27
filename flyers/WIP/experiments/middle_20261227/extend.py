"""The same endless middle with more copies: extend.py FILE.txt REPEAT COPIES OUT.txt   Only for units that repeat after a whole cycle, without a turn: then a copy is the unit itself, moved."""
import re, sys
def extend(file, every, copies):
    lines = open(file).read().splitlines(); words = [l for l in lines if l.startswith('word')]; n = len(words); cells = {s: [l.split(' ') for l in lines if l.startswith(f'cell {s} ')] for s in range(2 * every)}
    if words[:every] != words[every:2 * every]: raise SystemExit('the unit does not repeat after a whole cycle')
    a, b = sorted(tuple(map(int, c[3:])) for c in cells[0]), sorted(tuple(map(int, c[3:])) for c in cells[every]); step = [q - p for p, q in zip(a[0], b[0])]
    if [tuple(p + d for p, d in zip(c, step)) for c in a] != b: raise SystemExit('the copies are turned')
    new, out = every * copies, []; near = lambda s: s if s <= n // 2 else s - n; pistons, on = [], False
    for l in lines:
        p = l.split(' ')
        if p[0] == 'piston': on = int(p[1]) < every
        if p[0] in ('piston', 'role') and on: pistons.append(p)
    for u in range(-((copies - 1) // 2), copies // 2 + 1):
        name = lambda s: str((near(s) + every * u) % new); at = lambda p: [str(int(v) + u * d) for v, d in zip(p, step)]; listed = lambda w: w if w in '-*' else ','.join(name(int(x)) for x in w.split(','))
        out += [' '.join(['cell', name(s), c[2], *at(c[3:])]) for s in range(every) for c in cells[s]]
        out += [' '.join([p[0], name(int(p[1])), *p[2:5], *at(p[5:])] if p[0] == 'piston' else [*p[:6], *map(listed, p[6:])]) for p in pistons]
    return '\n'.join(words[k % every] for k in range(new)) + '\n' + '\n'.join(out)
if __name__ == '__main__': open(sys.argv[4], 'w').write(extend(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
