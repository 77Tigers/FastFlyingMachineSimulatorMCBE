"""The best of each climb with its graph: state.py OUT.."""
import json, sys
def kind(x):
    for b, on in (('A', (0, 1, 2, 3)), ('K', (0, 1, 2, 4)), ('G', (0, 1, 3, 4))):
        for k in range(6):
            if x == ''.join('10' if (s - k) % 6 in on else '00' for s in range(6)): return f'{b}{k}'
    return x
for o in sys.argv[1:]:
    c, f, w, a, l = json.load(open(o + '/best.json'))[0]; n = [f'{kind(x)}.{i}' for i, x in enumerate(w)]
    print(o, sum(max(0, x - 14) for x in l), 'sum', sum(l), f, ' '.join(f'{m}:{x}' for m, x in zip(n, l)), '|', ', '.join(f"{n[s]} {'p' if k == 'push' else 'l'} {n[v]} {m}" for v, k, s, m in sorted(a)))
