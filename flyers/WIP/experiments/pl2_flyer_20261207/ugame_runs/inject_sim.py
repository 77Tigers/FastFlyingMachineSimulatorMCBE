"""Real-sim u-game hits (hits.jsonl lines) tick by tick; blocks whose move was injected
(--free-moves) are teleported +1 at their move tick. Prints (good runs, runs) per hit.
Checked on a PL3 compact_slime hit (no injections, run with U.PL = 3): 5/5.

Usage (repo root): python flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs/inject_sim.py HITS.jsonl
"""
import json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import pl2_ugame as U
from fastflyer import Flyer, Block, Kind
from fastflyer.research import simulate

def design(rec):
    d = U.Design()
    for k, r, f in zip(rec["kind"], rec["row"], rec["face"]):
        d.add(k, tuple(r), None if f is None else tuple(f))
    n = len(d.kind)
    for i in range(n):
        d.ext[i] = None if rec["ext"][i] is None else tuple(rec["ext"][i])
        d.ret[i] = None if rec["ret"][i] is None else tuple(rec["ret"][i])
        d.src[i] = None if rec["src"][i] is None else tuple(rec["src"][i])
        d.visit[i] = None if rec["visit"][i] is None else (rec["visit"][i][0], tuple(rec["visit"][i][1]))
        m = rec["mover"][i]
        d.mover[i] = None if m is None else (m[0], m[1])
    for i in range(n):
        m = d.mover[i]
        if m is None or m[1] == "inject":
            continue
        if m[1] == "glue":
            d.slot[m[0]]["glue"] = d.slot[m[0]].get("glue", ()) + (i,)
        else:
            d.slot[m[0]][m[1]] = i
    for i in range(n):
        if d.visit[i] is not None:
            d.slot[d.visit[i][0]]["shuttle"] = i
    return d

def run(rec, periods=4, seeds=((0, 0), (1, 7), (2, 8), (5, 15), (42, 0))):
    L, u = rec["L"], rec["u"]
    d = design(rec)
    res = U.check(L, d, u)
    assert res is not None, "abstract check fails"
    blocks = U.build_blocks(L, d, u, res)
    tl = U.make_timeline(L, d, u)
    col, arr = tl[2], tl[3]
    inj = [i for i, m in enumerate(d.mover) if m and m[1] == "inject"]
    # start snapshot t0 used by build_blocks: recompute as there
    t0 = None
    # the start snapshot of build_blocks: the first tick whose cells match the built blocks
    cell = tl[4]
    for t in range(L):
        if all(U.vadd(cell(b, t), (4, 9, 9)) in blocks for b in range(len(d.kind))):
            t0 = t; break
    tmp = Path(tempfile.mkdtemp()); good = 0
    for seed, ph in seeds:
        f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=2)
        f.set((-20, 0, 0), Block(Kind.GLASS))
        for p, b in blocks.items():
            f.set(p, b)
        ok = True
        for k in range(periods * L):
            t = t0 + k
            g = next(p for p, b in f.blocks() if b.kind == Kind.GLASS)
            f.save(tmp / "a.flyer"); simulate(tmp / "a.flyer", tmp / "b.flyer", 1)
            f = Flyer.load(tmp / "b.flyer")
            g1 = next(p for p, b in f.blocks() if b.kind == Kind.GLASS)
            for b in inj:  # teleport b if it should have moved during tick t
                x = col(b, t + 1)
                if arr(b, x) == t:
                    old = U.vadd(cell(b, t), (4, 9, 9)); new = U.vadd(cell(b, t + 1), (4, 9, 9))
                    o = (old[0] - (-20) + g1[0], old[1] + g1[1], old[2] + g1[2])
                    nn = (new[0] - (-20) + g1[0], new[1] + g1[1], new[2] + g1[2])
                    blk = f.get(o) if hasattr(f, "get") else dict(f.blocks()).get(o)
                    if blk is None or dict(f.blocks()).get(nn) is not None:
                        ok = False; break
                    f.remove(o); f.set(nn, blk)
            if not ok:
                break
        g = next(p for p, b in f.blocks() if b.kind == Kind.GLASS)
        got = {(p[0] - g[0] - 20, p[1] - g[1], p[2] - g[2]): b for p, b in f.blocks() if b.kind != Kind.GLASS}
        want = {(x + periods, y, z): b for (x, y, z), b in blocks.items()}
        if ok and got == want:
            good += 1
    return good, len(seeds)

if __name__ == "__main__":
    for line in open(sys.argv[1]):
        rec = json.loads(line)
        print(run(rec))
