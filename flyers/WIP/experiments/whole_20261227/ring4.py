"""N2, aiming at PL5 everywhere: four chains of the PL5 kind, two tips, and a back in which the last segments pull each other in a ring: ring4.py LENGTH_A LENGTH_B OUT.t
A chain segment is pushed for its first move by the one behind and pulled for its last by the one in front. The last segment of a chain gives one move less than it gets, and misses its first move.
That move can be pulled by somebody who begins 2 ticks later. So four chains whose last segments begin at ticks 0, 2, 4 and 6: each pulls the one before it, the first pulls the last. Now EVERY segment gives two and gets two. Two chains meet in a tip if their ends begin at the same tick: 0 and 4 with LENGTH and LENGTH + 1 segments, 2 and 6 as well.
Reach of the ring by the distances of `options`: 2 blocks for four arrows. Two last segments that push each other (the best of twist.py) need 6 for two."""
import sys
def text(a, b):
    words, arrows, lasts = [], [], {}; add = lambda begin: words.append('word ' + ''.join('1' if (t - begin) % 8 in (0, 2) else '0' for t in range(8))) or len(words) - 1
    for start, n in ((0, a), (2, b)):
        ends = []
        for begin, length in ((start, n), (start + 4, n + 1)):
            line = [add(begin - 4 * i) for i in range(length)]; lasts[begin] = line[0]; ends.append(line[-1]); arrows += [x for p, q in zip(line, line[1:]) for x in (f'arrow {q} push {p} 1', f'arrow {p} pull {q} 1')]
        tip = add(start - 4 * n); arrows += [x for e in ends for x in (f'arrow {tip} push {e} 1', f'arrow {e} pull {tip} 1')]
    arrows += [f'arrow {lasts[t]} pull {lasts[(t + 2) % 8]} 1' for t in lasts]; return '\n'.join(words + arrows) + '\n'
if __name__ == '__main__': open(sys.argv[3], 'w').write(text(int(sys.argv[1]), int(sys.argv[2])))
