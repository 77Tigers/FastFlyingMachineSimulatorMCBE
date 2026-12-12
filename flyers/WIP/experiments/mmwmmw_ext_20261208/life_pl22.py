from life import *
v = 0
# PL22-like: pull at run starts (stickies fire v, v+3), push at run ends (pushers fire v+2, v+5); four lanes
spec = [('S1', 'pull', v, (0, 0), 0), ('P2', 'push', v + 2, (1, 1), 0), ('S4', 'pull', v + 3, (0, 1), 0), ('P5', 'push', v + 5, (1, 0), 0)]
d, base, out = scan(v, spec)
print('base', [e for e in base if e[0] != 'no_carrier'])
for k, rows in out.items():
    print('==', k)
    for p, fx in rows: print('  ', p, fx)
