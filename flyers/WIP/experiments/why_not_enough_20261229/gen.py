"""Graphs for the high speeds, K moves in 2K + 4 ticks (5K / (K + 2) blocks per second), as the record flyers have them: gen.py K TURNS CHAIN PULLS > GRAPH.t
Everybody stands still for two slots of two ticks, and is pushed by one that does so two slots later. A ring closes after (K + 2) / 2 segments (K + 2 if K is odd); TURNS: it goes round so many times first.
CHAIN: so many segments in front, the first of them beside the ring's own next one (loop_of_8_and_chain_437). PULLS 1: everybody but the last two of the chain makes one move by being pulled from ahead."""
import sys
def make(k, turns=1, chain=0, pulls=1):
    slots = k + 2; size = (slots // 2 if k % 2 == 0 else slots) * turns; name = {}
    order = [('r', i) for i in range(size)] + [('c', i) for i in range(chain)]; name = {s: i for i, s in enumerate(order)}
    # Ring segment i is pushed by i - 1; the chain begins beside segment 1 of the ring, pushed by segment 0.
    phase = {s: s[1] if s[0] == 'r' else s[1] + 1 for s in order}; word = lambda s: ''.join('00' if (j + 2 * phase[s]) % slots in (0, 1) else '10' for j in range(slots))
    lines = [f'word {word(s)}' for s in order]
    for s in order:
        behind = ('r', (s[1] - 1) % size) if s[0] == 'r' else ('c', s[1] - 1) if s[1] else ('r', 0)
        ahead = ('r', (s[1] + 1) % size) if s[0] == 'r' else ('c', s[1] + 1)
        if chain and s in (('r', 0), ('r', 1)): ahead = ('c', s[1])
        if s[0] == 'c' and s[1] >= chain - 2 or not pulls or ahead not in name: ahead = None
        if ahead: lines.append(f'arrow {name[s]} pull {name[ahead]} 1')
        lines.append(f'arrow {name[s]} push {name[behind]} {k - bool(ahead)}')
    return '\n'.join(lines) + '\n'
if __name__ == '__main__': print(make(*map(int, sys.argv[1:])), end='')
