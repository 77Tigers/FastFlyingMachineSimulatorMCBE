"""N2: bank/pl6/ring8_2p5 with longer chains: ladder.py LENGTH OUT.t
Its graph is a back segment that is only pulled, by two chains, and a tip that pulls both. In the chains every segment is pushed once by the one behind it and pulled once by the one in front. The words repeat every 4 segments, half a cycle later, so LENGTH (segments per chain between back and tip) is 3, 7, 11, .."""
import sys
STEP = [(0, 6), (2, 6), (0, 2), (0, 4)]  # moves of the segments 1, 2, 3 and 4 after the back, whose moves are (0, 4)
def text(length, heavier=0):
    word = lambda i, late: ''.join('1' if t in {(m + late + 4 * ((i - 1) // 4)) % 8 for m in STEP[(i - 1) % 4]} else '0' for t in range(8))
    lines = [[0, *range(1 + k * length, 1 + (k + 1) * length), 2 * length + 1] for k in (0, 1)]; words = ['10001000'] + [word(i, 4 * k) for k in (0, 1) for i in range(1, length + 1)] + ['10001000']; out = [f'word {w}' for w in words]
    for line in lines: out += [f'arrow {b} push {a} 1' for a, b in zip(line, line[1:])] + [f'arrow {a} pull {b} 1' for a, b in zip(line, line[1:])]
    return '\n'.join(out + [f'extra {i} {heavier}' for i in range(len(words)) if heavier]) + '\n'
if __name__ == '__main__': open(sys.argv[2], 'w').write(text(int(sys.argv[1])))
