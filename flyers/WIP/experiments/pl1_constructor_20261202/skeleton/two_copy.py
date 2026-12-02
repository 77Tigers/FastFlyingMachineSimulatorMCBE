"""Two copies of the PQOUD skeleton: A in plane z=1, B in plane z=2 (B shifted by T ticks and
DX cells). A's observer faces +Z; its one pulse per period (stage 34 of each period, at
(6+p, 3)) powers B's P for B's action 10, replacing that injection. Injectors: A from z=0
facing +Z, B from z=3 facing -Z. Uses the single-copy timeline of drive.py (identical for all
seeds/phases). Usage (repo root): python .../skeleton/two_copy.py [PERIODS]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import timeline as TL
import drive as D
from fastflyer import Flyer, Block, Kind
from fastflyer.research import simulate

T, DX = 2, 2
ZA, ZB = 1, 2
PZ, NZ, PX = 4, 5, 0


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=1)
    f.set((0, 0, 0), Block(Kind.GLASS))
    for z, dx, ofacing in ((ZA, 0, PZ), (ZB, DX, PX)):
        for k, (x, y) in D.START.items():
            p = (D.X0 + x + dx, y, z)
            if k == "O":
                f.set(p, Block.observer(ofacing))
            else:
                d, st = D.PISTONS[k]
                f.set(p, Block.piston(d, sticky=st))
    return f


def run(seed, phase, periods, rec):
    f = build(seed, phase)
    events = {}
    for t, names in rec:
        for nm, x, y in names:
            events.setdefault(t, []).append((x, y, ZA, ZA - 1, PZ))
            tb = t + T
            # drop B's injection that A's observer pulse supplies: B's P firing action 10
            if nm == "P" and y == 3:
                continue
            events.setdefault(tb, []).append((x + DX, y, ZB, ZB + 1, NZ))
    last = max(events)
    dropped = sum(1 for t, n in rec for nm, x, y in n if nm == "P" and y == 3)
    for t in range(last + 12):
        added = []
        for x, y, z, zi, fac in events.get(t, []):
            b = f.get((x, y, z))
            if b is None or b.kind != Kind.PISTON:
                return False, f"tick {t}: no piston at {(x, y, z)}", dropped
            f.set((x, y, zi), Block.observer(fac, powered=True))
            added.append((x, y, zi))
        src, dst = D.TMP / "a.flyer", D.TMP / "b.flyer"
        f.save(src)
        simulate(src, dst, 1)
        f = Flyer.load(dst)
        for p in added:
            f.remove(p)
    # final check: both planes shifted by `periods` (the trailing action 1 of the next period
    # has run too: U is one further)
    want = {}
    for z, dx in ((ZA, 0), (ZB, DX)):
        for k, (x, y) in D.START.items():
            x2 = x + periods + (1 if k == "U" else 0)
            want[(D.X0 + x2 + dx, y, z)] = k
    got = {}
    for p, b in f.blocks():
        if p[2] in (ZA, ZB) and b.kind not in (Kind.PISTON_ARM, Kind.GLASS):
            if b.kind == Kind.OBSERVER:
                got[p] = "O"
            else:
                got[p] = next(k for k, (d, st) in D.PISTONS.items() if d == b.direction and st == b.sticky)
    ok = got == want and D.quiet(f)
    return ok, ("ok" if ok else f"got {sorted(got.items())} want {sorted(want.items())}"), dropped


if __name__ == "__main__":
    periods = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    okt, rec, log = TL.timeline(periods)
    assert okt
    res = []
    for seed in [0, 1, 2, 5, 42]:
        for ph in [0, 7, 8, 15]:
            ok, msg, dropped = run(seed, ph, periods, rec)
            res.append(ok)
            print(f"seed={seed} phase={ph} ok={ok} dropped_injections={dropped} {msg[:300]}", flush=True)
    print(f"passed {sum(res)}/{len(res)}")
