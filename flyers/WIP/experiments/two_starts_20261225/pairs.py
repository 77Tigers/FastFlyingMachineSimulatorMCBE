"""Every push and pull between two words (A mmmmww, K mmmwmw, G mmwmmw, even ticks), the victim turned to phase 0: pairs.py EXE   Per job: slot of the move (2 ticks each), step forward of the law of reaching
back, and @ the slot in which the piston fires. Power for a fire in slot f: a redstone block of a word that starts at f after a rest, or an observer of one that starts at f - 1."""
import sys, os
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here + '/../five_directions_20261224'); exe = os.path.abspath(sys.argv[1]); sys.argv[1] = exe
import paper as P, second_pull as R
P.exe = exe
names = [f'{b}{k}' for b in 'AKG' for k in range(3 if b == 'G' else 6)]; W = {n: P.word(n[0], int(n[1])) for n in names}
start = lambda w: [k for k in range(6) if w[2 * k] == '1' and w[(2 * k - 2) % 12] == '0']
print('fires that a segment can power (* redstone, \' observer):'); [print('  ', n, *[f'{k}*' for k in start(W[n])], *[f"{(k + 1) % 6}'" for k in start(W[n])]) for n in ('A0', 'K0', 'G0')]
for v in ('A0', 'K0', 'G0'):
    print(f'\nmoved: {v}, slots', *[k for k in range(6) if W[v][2 * k] == '1'])
    for s in names:
        if s == v: continue
        st = R.steps(W[v], W[s]); fire = {}
        for t, kind, contact, ticks in P.options(W[v], W[s]):
            fire[kind, t] = t if kind == 'push' else t - 2
        out = [f"{k[2:]}{t // 2}({'/'.join(f'{x:+.1f}' for x in sorted(st[k][t]))}@{(t // 2 - (k == 'pull')) % 6})" for k in ('push', 'pull') for t in sorted(st.get(k, {}))]
        if out: print(f'  by {s}: ', *out)
