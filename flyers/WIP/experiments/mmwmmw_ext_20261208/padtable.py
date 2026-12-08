"""Pad table for a push-then-pull lane (victim class v, contact x0=0 in the slot-0 frame).
For a glue cell lateral to the lane at slot-0 x = dx, moving with class c, print per slot what it touches:
  C = carries (both move), r = rider-ish (glue moves, piston moves with someone else -> counted twice), 
  F = glue moves next to frozen piston (ok unless fire slot of a sticky / foreign piston), . = nothing"""
import sys
def D(c):  # class c rests c, c+3
    w = [0 if t % 3 == c % 3 else 1 for t in range(6)]
    return w, [sum(w[:t]) for t in range(7)]
v = int(sys.argv[1]) if len(sys.argv) > 1 else 0
wv, Dv = D(v)
f = v + 1
# piston x at start of each slot t=0..5 (slot-0 frame); frozen at f, f+1
def traj(x_at_f, f):
    X = {}
    X[f % 6] = x_at_f
    x = x_at_f
    for k in range(1, 6):
        t = (f + k) % 6
        prev = (f + k - 1) % 6
        frozen = prev in (f % 6, (f + 1) % 6)
        x += 0 if frozen else 1
        X[t] = x
    for t in range(6):
        if t < f % 6: X[t] -= 4
    return X
def mv(f, t): return t % 6 not in (f % 6, (f + 1) % 6)
pist = {'Pa': (traj(0 + Dv[f % 6] - 1, f), f, False), 'Pb': (traj(0 + Dv[f % 6] + 3, f), f, True)}
for name, (X, ff, st) in pist.items():
    print(name, 'fire', ff % 6, 'x by slot', [X[t] for t in range(6)])
print('contact x by slot', [Dv[t] for t in range(6)])
for c in range(3):
    wc, Dc = D(c)
    rel = {0: 'own', 1: 'C', 2: 'E'}[(c - v) % 3]
    print(f'--- carrier class {c} ({rel})  word', ''.join('m' if x else 'w' for x in wc))
    for dx in range(-6, 7):
        row = []
        for t in range(6):
            gx = dx + Dc[t]; s = ''
            for name, (X, ff, st) in pist.items():
                if X[t] == gx:
                    gm, pm = wc[t], mv(ff, t)
                    if t == ff % 6 and gm: s += name[1] + '!'          # glue moves next to piston in its fire slot
                    elif gm and pm: s += name[1] + 'C'
                    elif gm: s += name[1] + 'F'
                    elif pm: s += name[1] + 'p'
                    else: s += name[1] + '-'
            row.append(f'{s or ".":4s}')
        print(f'dx {dx:3d} ' + ' '.join(row))
