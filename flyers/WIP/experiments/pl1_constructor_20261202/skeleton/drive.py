"""Run the 5-block PL1 move-game skeleton (PQOUD) in the real simulator with injected power.

Power is injected by placing, before a tick, a powered observer at z=+1 above the piston to fire,
facing -Z; it soft-powers that piston at the tick's power stage and is removed after the tick.
Every tick runs through `fastflyer-sim SRC DST 1` (the RNG state is saved in the file, so this
is the same as one continuous run).

Usage (repo root): python flyers/WIP/experiments/pl1_constructor_20261202/skeleton/drive.py [PERIODS]
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind  # noqa: E402
from fastflyer.research import simulate  # noqa: E402

PX, NX, PY, NY, PZ, NZ = range(6)
X0 = 2  # margin so coordinates stay nonnegative

# kind -> (direction, sticky)
PISTONS = {"P": (PX, False), "Q": (NX, True), "U": (PY, True), "D": (NY, True)}
START = {"D": (0, 3), "O": (3, 3), "P": (0, 1), "Q": (2, 2), "U": (1, 1)}
# (actor, how, target, from, to); `spush` = sticky push that needs the hold-drop trick
ACTIONS = [
    ("P", "push", "U", (1, 1), (2, 1)),
    ("D", "pull", "P", (0, 1), (0, 2)),
    ("Q", "pull", "P", (0, 2), (1, 2)),
    ("U", "spush", "Q", (2, 2), (2, 3)),
    ("Q", "pull", "D", (0, 3), (1, 3)),
    ("U", "pull", "Q", (2, 3), (2, 2)),
    ("P", "push", "Q", (2, 2), (3, 2)),
    ("Q", "pull", "P", (1, 2), (2, 2)),
    ("U", "spush", "P", (2, 2), (2, 3)),
    ("P", "push", "O", (3, 3), (4, 3)),
    ("U", "pull", "P", (2, 3), (2, 2)),
    ("Q", "spush", "P", (2, 2), (1, 2)),
    ("D", "spush", "P", (1, 2), (1, 1)),
]


def check_move_law():
    """Replay the action list in the relaxed move game and confirm it ends shifted by +1."""
    pos = dict(START)
    dirs = {"P": (1, 0), "Q": (-1, 0), "U": (0, 1), "D": (0, -1)}
    for actor, how, target, a, b in ACTIONS:
        occ = {v: k for k, v in pos.items()}
        ax, ay = pos[actor]
        fx, fy = dirs[actor]
        assert pos[target] == a, (actor, how, target, pos)
        if how in ("push", "spush"):
            assert a == (ax + fx, ay + fy) and b == (ax + 2 * fx, ay + 2 * fy) and b not in occ
        else:
            assert actor in "QUD" and a == (ax + 2 * fx, ay + 2 * fy) and b == (ax + fx, ay + fy) and b not in occ
        pos[target] = b
    assert pos == {k: (x + 1, y) for k, (x, y) in START.items()}, pos


def build(seed, phase):
    f = Flyer(phase_x=phase, phase_z=phase, rng_state=seed, push_limit=1)
    # inert glass anchor at the origin: saving normalises coordinates to the minimum corner,
    # so the anchor keeps every coordinate fixed across ticks
    f.set((0, 0, 0), Block(Kind.GLASS))
    for k, (x, y) in START.items():
        if k == "O":
            f.set((X0 + x, y, 0), Block.observer(PX))  # faces +X: nothing there ever powers
        else:
            d, st = PISTONS[k]
            f.set((X0 + x, y, 0), Block.piston(d, sticky=st))
    return f


TMP = Path(tempfile.mkdtemp())


def tick(f, fire):
    """One tick with injected power for the pistons at the positions in `fire`."""
    added = []
    for (x, y) in fire:
        b = f.get((x, y, 0))
        assert b is not None and b.kind == Kind.PISTON, (x, y, b)
        f.set((x, y, 1), Block.observer(NZ, powered=True))
        added.append((x, y, 1))
    src, dst = TMP / "a.flyer", TMP / "b.flyer"
    f.save(src)
    simulate(src, dst, 1)
    g = Flyer.load(dst)
    for p in added:
        g.remove(p)
    return g


def layer(f):
    return {(p[0], p[1]): b for p, b in f.blocks()
            if p[2] == 0 and b.kind not in (Kind.PISTON_ARM, Kind.GLASS)}


def quiet(f):
    return all(not b.moving and (b.kind != Kind.PISTON or (b.state == 0 and not b.angry))
               for _, b in f.blocks())


def expected(pos):
    return {(X0 + x, y): k for k, (x, y) in pos.items()}


def run(seed, phase, periods):
    f = build(seed, phase)
    pos = dict(START)  # logical positions (without X0)
    log = []
    t = 0
    # one extra action (period `periods`, action 1) closes the last hold-drop chain 12-13-1
    stream = [(p, i) for p in range(periods) for i in range(len(ACTIONS))] + [(periods, 0)]
    k = 0
    while k < len(stream):
        # a chain: an action, plus (for each sticky push) the next action fired 2 ticks later
        chain = [k]
        while ACTIONS[stream[chain[-1]][1]][1] == "spush" and chain[-1] + 1 < len(stream):
            chain.append(chain[-1] + 1)
        sched = {}  # tick offset -> list of logical positions to power
        for j, idx in enumerate(chain):
            per, i = stream[idx]
            actor = ACTIONS[i][0]
            sched.setdefault(2 * j, []).append(("fire", actor))
            if ACTIONS[i][1] == "spush" and j + 1 < len(chain):
                sched.setdefault(2 * j + 2, []).append(("hold", actor))
        # positions are resolved at fire time from the logical state (actors are moved by
        # earlier chain members only through their own targets, so track as we go)
        cur = dict(pos)
        done = 0
        off = 0
        while True:
            fire = []
            for what, actor in sched.get(off, []):
                x, y = cur[actor]
                fire.append((X0 + x, y))
            if off in sched:
                # apply the logical moves of chain members fired at this offset
                for what, actor in sched[off]:
                    if what == "fire":
                        per, i = stream[chain[done]]
                        _actor, _how, tg, src, dst = ACTIONS[i]
                        cur[tg] = (dst[0] + per, dst[1])
                        done += 1
            f = tick(f, fire)
            t += 1
            off += 1
            if off > max(sched) and quiet(f):
                break
            if off > max(sched) + 12:
                return False, t, f"no quiescence after chain {[stream[c] for c in chain]}", log
        pos = cur
        got = {p: b for p, b in layer(f).items()}
        exp = expected(pos)
        names = {}
        for p, b in got.items():
            if b.kind == Kind.OBSERVER:
                names[p] = "O"
            else:
                names[p] = next(k2 for k2, (d, st) in PISTONS.items() if d == b.direction and st == b.sticky)
        if names != exp:
            return False, t, f"mismatch after chain {[stream[c] for c in chain]}: got {sorted(names.items())} want {sorted(exp.items())}", log
        log.append((t, [stream[c] for c in chain]))
        k = chain[-1] + 1
    return True, t, "ok", log


if __name__ == "__main__":
    check_move_law()
    periods = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    results = []
    for seed in [0, 1, 2, 5, 42]:
        for ph in [0, 7, 8, 15]:
            ok, t, msg, log = run(seed, ph, periods)
            results.append(ok)
            print(f"seed={seed} phase={ph} ok={ok} ticks={t} {msg}", flush=True)
    print(f"passed {sum(results)}/{len(results)}")
    if len(sys.argv) > 2:
        ok, t, msg, log = run(0, 0, periods)
        for row in log:
            print(row)
