"""2-fold 6-ring of bridged split plates from the link tables (links_v_r.json): X0 (class 0, lanes rot o0 = 0),
X1 = X0 + s0 (rot r0), X2 = X1 + s1 (rot r0 + r1), X3..X5 = rot180 images (+3 slots).  Closure: X3 = R(X0) must
sit at s2 from X2 with rot r0 + r1 + r2 = 2, so dx0 + dx1 + dx2 = 0, dy / dz sums even, and X0's yz offset from the
axis is -(sum)/2.  Ranks chains by the needs the two ring links cover (table), then checks the best with the full
6-body checker.  python ring6.py [top]   (< 5 s)   -> ring6_best.json"""
import sys, json, time, itertools
from split import plate, LANES
from spacetime import Design, sx
t0 = time.time()
rot = lambda l: (-l[1], l[0])
def rotv(s, q):     # rotate offset (dx, dy, dz) by q quarter turns in yz
    dx, dy, dz = s
    for _ in range(q % 4): dy, dz = -dz, dy
    return (dx, dy, dz)
def lanes_of(q):
    ls = list(LANES)
    for _ in range(q % 4): ls = [rot(l) for l in ls]
    return ls
R = lambda p: (p[0], -p[1], -p[2])
def img(p, s): return (sx(R(p), -2), s - 3) if s >= 3 else (sx(R(p), 2), s + 3)
def build(chain):
    """chain = [(s0, r0), (s1, r1)]; returns Design or None (if closure parity fails)."""
    (s0, r0), (s1, r1) = chain
    o = [0, r0 % 4, (r0 + r1) % 4]
    # absolute offsets: link offsets are in the V frame (V's lanes rotated by o[n])
    p = [(0, 0, 0)]
    p.append(tuple(a + b for a, b in zip(p[0], rotv(s0, o[0]))))
    p.append(tuple(a + b for a, b in zip(p[1], rotv(s1, o[1]))))
    return o, p
def design(o, p, shift):
    d = Design(); names = ['X%d' % i for i in range(6)]; mats = ['S', 'H', 'S', 'H', 'S', 'H']
    for n in range(3):
        q = tuple(a + b for a, b in zip(p[n], shift))
        plate(n, q[0], d=d, name=names[n], mat=mats[n], off=(0, q[1], q[2]), lanes=lanes_of(o[n]), bridge=True)
    for n in range(3):
        a, b = names[n], names[n + 3]
        d.body(b, d.bodies[a].word, mats[n + 3])
        for c, k in d.bodies[a].cells.items(): d.bodies[b].cells[R(c)] = k
    for pi in list(d.pistons):
        q, f2 = img(pi.pf, pi.f)
        i = names.index(pi.victim)
        d.piston(pi.name.replace(pi.victim, names[i + 3]), pi.sticky, f2, q, names[i + 3])
    return d
if __name__ == '__main__':
    TOP = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    L = {}
    for v in range(3):
        for r in range(4):
            L[(v, r)] = json.load(open('links_%d_%d.json' % (v, r)))['links']
    cands = []
    for r0, r1 in itertools.product(range(4), repeat=2):
        r2 = (2 - r0 - r1) % 4
        for l0 in L[(0, r0)]:
            for l1 in L[(1, r1)]:
                for l2 in L[(2, r2)]:
                    o, p = build([(l0['s'], r0), (l1['s'], r1)])
                    s2 = rotv(l2['s'], o[2])
                    end = tuple(a + b for a, b in zip(p[2], s2))       # = R(X0 position) relative frame
                    # X3 at R(X0) about the axis: X0 at (0, y0, z0) -> X3 at (0, -y0, -z0); X3 - X0 = end
                    if end[0] != 0 or end[1] % 2 or end[2] % 2: continue
                    shift = (0, -end[1] // 2, -end[2] // 2)
                    T = lambda l, k: {tuple(x) for x in l[k]}
                    cov = [T(l0, 'cv') | T(l2, 'cw'), T(l1, 'cv') | T(l0, 'cw'), T(l2, 'cv') | T(l1, 'cw')]
                    score = sum(len(c) for c in cov)
                    cands.append((score, o, p, shift, (l0['s'], r0), (l1['s'], r1), (l2['s'], r2)))
    cands.sort(key=lambda c: -c[0])
    print(len(cands), 'closing chains; best table scores', [c[0] for c in cands[:10]], '%.1fs' % (time.time() - t0))
    best = None; clean = []
    START = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    for c in cands[START:START + TOP]:
        d = design(c[1], c[2], c[3]); e = d.check()
        hard = [x for x in e if x[0] != 'no_carrier']
        if hard: continue
        nc = sum(x[0] == 'no_carrier' for x in e)
        clean.append({'o': c[1], 'p': c[2], 'shift': c[3], 'links': [c[4], c[5], c[6]], 'uncovered': nc, 'score': c[0]})
        if best is None or nc < best[0]:
            best = (nc, c); print('clean chain', c[0], 'uncovered', nc, c[1:], flush=True)
        if time.time() - t0 > 4.5: break
    if best:
        c = best[1]; json.dump({'o': c[1], 'p': c[2], 'shift': c[3], 'links': [c[4], c[5], c[6]], 'uncovered': best[0]}, open('ring6_best.json', 'w'))
    json.dump(clean, open('ring6_clean_%d.json' % START, 'w')); print(len(clean), 'clean', '%.1fs' % (time.time() - t0))
