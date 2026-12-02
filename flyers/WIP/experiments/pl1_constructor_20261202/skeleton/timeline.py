"""Record the single-copy injection timeline of drive.py (identical for every seed/phase)."""
import sys
sys.argv = [sys.argv[0]]
import drive as D

def timeline(periods=3):
    rec = []
    orig = D.tick
    state = {"t": 0}
    def tick(f, fire):
        # name the actor at each fired position
        names = []
        for (x, y) in fire:
            b = f.get((x, y, 0))
            nm = next(k for k, (d, st) in D.PISTONS.items() if d == b.direction and st == b.sticky)
            names.append((nm, x, y))
        rec.append((state["t"], names))
        state["t"] += 1
        return orig(f, fire)
    D.tick = tick
    ok, t, msg, log = D.run(0, 0, periods)
    D.tick = orig
    return ok, rec, log

if __name__ == "__main__":
    ok, rec, log = timeline(2)
    print(ok)
    for t, n in rec:
        if n: print(t, n)
