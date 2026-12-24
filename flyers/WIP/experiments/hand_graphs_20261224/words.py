"""Names of words. A = mmmmww, K = mmmwmw, G = mmwmmw (12 ticks), B = mmmww, C = mmwmw (10 ticks), with how many slots of 2 ticks later: A2.
2325+3: moves after gaps of 2, 3, 2 and 5 ticks, 3 ticks later. 2226+4 is A2. Or the word itself: 101010100000."""
BASE = {'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4), 'B': (0, 1, 2), 'C': (0, 1, 3)}
def turn(w, by): by %= len(w); return w[-by:] + w[:-by] if by else w
def text(n):
    if '+' in n: gaps, by = n.split('+'); return turn(''.join('1' + '0' * (int(g) - 1) for g in gaps), int(by))
    if n[0] in '01': return n
    count = 5 if n[0] in 'BC' else 6; on = {(k + int(n[1:])) % count for k in BASE[n[0]]}
    return ''.join('10' if k in on else '00' for k in range(count))
