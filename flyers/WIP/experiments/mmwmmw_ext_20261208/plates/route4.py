import sys, time
sys.path.insert(0, '../../../../../tools')
from closed4 import build, report, S, IMG
from spacetime_route import route
d = build()
def tie(b, p):
    b2 = IMG[b]; q = S(p)
    return (b2, (q[0] - d.bodies[b2].D[3], q[1], q[2]))
boxes = {'P': ((-2, 7), (-3, 3), (-2, 2)), 'Q': ((-4, 8), (-5, 5), (-3, 3)),
         'T1': ((-5, 7), (-1, 5), (-3, 2)), 'T4': ((-5, 7), (-5, 1), (-2, 3))}
def main():
    T = time.time()
    sol = route(d, boxes, budget=float(sys.argv[1]) if len(sys.argv) > 1 else 3.0, tie=tie, first='first' in sys.argv)
    print(sol, round(time.time() - T, 1))
    if sol:
        report(d); print({k: len(v.cells) for k, v in d.bodies.items()})
if __name__ == '__main__': main()
