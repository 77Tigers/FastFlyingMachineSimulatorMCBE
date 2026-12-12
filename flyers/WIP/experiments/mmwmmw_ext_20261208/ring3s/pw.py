"""power-source scan for r3.py: every RB / observer (with its image) that fixes power errors without new hard errors."""
import sys, json, os, time
import r3
t0 = time.time()
spec = r3.SPEC
d = r3.build(spec); base = d.check()
key = lambda e: repr(e)
bk = {key(e) for e in base if e[0] != 'no_carrier'}
box = json.loads(os.environ.get('R3BOX', '[[-5, 6], [-2, 3], [-2, 3]]'))
out = []
for b in 'ABC':
    for x in range(box[0][0], box[0][1] + 1):
        for y in range(box[1][0], box[1][1] + 1):
            for z in range(box[2][0], box[2][1] + 1):
                c = (x, y, z)
                if any(c in dd.cells or r3.R(c) in dd.cells for dd in d.bodies.values()): continue
                for kind in ['R'] + [('O', i) for i in range(6)]:
                    s2 = dict(spec); s2['cells'] = spec['cells'] + [(b, 'R', c) if kind == 'R' else (b, 'O', c, kind[1])]
                    e = r3.build(s2).check()
                    ek = {key(x) for x in e if x[0] != 'no_carrier'}
                    if ek - bk: continue
                    fixed = sorted(x[2] for x in base if x[0] == 'power' and key(x) not in ek)
                    if fixed: out.append((len(fixed), b, c, kind, fixed))
    if time.time() - t0 > 4.5: print('time cap'); break
out.sort(key=lambda o: -o[0])
for o in out[:60]: print(o)
print('%.1fs' % (time.time() - t0))
