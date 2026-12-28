"""N2: a back, one segment that begins two chains, and the tip where they meet: pair.py FLYER FROM START LENGTH OUT.t [HEAVIER]
In the chains a segment is pushed once by the one behind it and pulled once, for its last move, by the one in front (middle_20261227). FROM is the segment of the back that pushes the first one, which begins to move at tick START."""
import sys; from grow import timing
def text(file, source, start, length, heavier=1, c=8):
    t = [l for l in timing(file).splitlines() if l and not l.startswith('loads')]; words = [l for l in t if l.startswith('word')]; dots = [l for l in t if l.startswith('dot')]; old = [l for l in t if l[:4] not in ('word', 'dot ')]; n = len(words); word = lambda s: 'word ' + ''.join('1' if (x - s) % c in (0, 2) else '0' for x in range(c))
    first = n; lines = [[first] + [n + 1 + k * length + i for i in range(length)] for k in (0, 1)]; tip = n + 1 + 2 * length; count = tip + 1 - n
    words += [word(start)] + [word(start - 4 * (i + 1)) for _ in (0, 1) for i in range(length)] + [word(start - 4 * (length + 1))]; new = [f'arrow {first} push {source} 1', f'arrow {first} pull {lines[0][1]} 1']
    for line in lines:
        new += [f'arrow {v} push {s} 1' for s, v in zip(line, line[1:])] + [f'arrow {v} pull {s} 1' for v, s in zip(line[1:], line[2:] + [tip])] + [f'arrow {tip} push {line[-1]} 1']
    old = [' '.join([*p[:3], str(int(p[3]) + count * (int(p[3]) >= n)), *p[4:]]) if (p := l.split())[0] == 'arrow' else l for l in old]
    return '\n'.join(words + dots + old + new + [f'extra {i} {heavier}' for i in range(n, tip + 1)]) + '\n'
if __name__ == '__main__': open(sys.argv[5], 'w').write(text(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[6]) if len(sys.argv) > 6 else 1))
