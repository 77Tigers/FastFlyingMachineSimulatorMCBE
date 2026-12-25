"""Who can make which move of a mmmmww (A), mmmwmw (K) or mmwmmw (G) segment, alone: partners.py [BASE BASE]   Per lag (the partner runs so many ticks later): kind and slot, and the step (partner's glue beside the piston -> contact), as x counted at even speed."""
import sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../five_directions_20261224')); import paper as P
P.exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../target/release/graph-construct.exe'))
W = {'A': '101010100000', 'K': '101010001000', 'G': '101000101000'}
mean = lambda w: sum(w[:t].count('1') - 4 * t / 12 for t in range(12)) / 12
def rows(v, s, lags=range(12)):
    for L in lags:
        w = P.turned(W[s], (12 - L) % 12)
        if w == W[v]: continue
        got = collections.defaultdict(set)
        for t, kind, contact, ticks in P.options(W[v], w):
            slot = [i for i in range(12) if W[v][i] == '1'].index(t) + 1
            for q, by in ticks:
                for who, x in by:
                    if who == 's': got[kind, slot].add(round(contact - x + mean(W[v]) - mean(w), 2))
        yield L, dict(got)
if __name__ == '__main__':
    v, s = sys.argv[1:3] if sys.argv[2:] else 'AA'
    for L, got in rows(v, s): print(f'{s} {L:2} later:', ', '.join(f'{k}{n} {sorted(x)}' for (k, n), x in sorted(got.items())) or '-')
