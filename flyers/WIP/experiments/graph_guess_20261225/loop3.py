"""The loops of three pushes of flyers, lightest first, and the twin in front that pulls the second one: loop3.py FLYER ..   Prints LOADS FLYER:hub,S,arm[,twin] as lighten.py wants it. hub is pushed by the arm, S by the hub, the arm by S."""
import sys, lighten as L, core as C, view as V
def loops(f):
    w, W = V.world(f); P = V.pistons(w, W); n = range(len(W.segments)); push = {(s, q.victim) for q, x, who, l in P if not q.sticky for s in who - {q.victim}}; pull = {(s, q.victim) for q, x, who, l in P if q.sticky for s in who - {q.victim}}
    for a, b in sorted(push):
        for c in n:
            if a not in (b, c) and (b, c) in push and (c, a) in push: yield a, b, c, [s for s, v in pull if v == b and s not in (a, b, c)], [s for s, v in pull if v == c and s not in (a, b, c)]
if __name__ == '__main__':
    out = []
    for f in sys.argv[1:]:
        for a, b, c, twin, _ in loops(f):
            core = [a, b, c] + twin[:1]; W, some, feeds, cells = L.world(f, core); l = C.loads(W, core, cells, some); out.append((sum(list(l.values())[:3]), list(l.values()), f + ':' + ','.join(map(str, core))))
    for o in sorted(out): print(*o)
