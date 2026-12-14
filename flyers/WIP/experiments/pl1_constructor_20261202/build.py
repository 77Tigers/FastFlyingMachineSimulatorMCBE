"""Hand-built PL1 constructor-primitive gadgets (no search). Run from the repo root:
    python flyers/WIP/experiments/pl1_constructor_20261202/build.py
Writes gadgets/<name>_s<seed>_p<phase>.flyer for several RNG seeds and X/Z phases."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from fastflyer import Flyer, Block, Kind

PX, NX, PY, NY, PZ, NZ = range(6)
OUT = Path(__file__).parent / "gadgets"
STONE = Block(Kind.SMOOTH_STONE)
GLAZED = Block(Kind.GLAZED_TERRACOTTA)


def relay(f):
    # O0 (powered) -> P1 pushes O1 -> O1 faces P2's back -> P2 pushes O2 -> O2 faces P3's back -> P3 pushes stone
    f.set((0, 0, 0), Block.observer(PX, powered=True))
    f.set((1, 0, 0), Block.piston(PX))
    f.set((2, 0, 0), Block.observer(PY))          # pushed to (3,0,0), then faces (3,1,0)
    f.set((3, 1, 0), Block.piston(PY))
    f.set((3, 2, 0), Block.observer(PX))          # pushed to (3,3,0), then faces (4,3,0)
    f.set((4, 3, 0), Block.piston(PX))
    f.set((5, 3, 0), STONE)                       # pushed to (6,3,0)


def install_fire(f):
    # A pushes cargo piston C from (1,0,0) to (2,0,0); B pushes observer O to (2,0,-1), behind C (C faces +z)
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX))            # A
    f.set((1, 0, 0), Block.piston(PZ))            # C (cargo), front (1,0,1) empty while travelling
    f.set((2, 0, 1), STONE)                       # C's target once installed: pushed to (2,0,2)
    f.set((2, 0, -4), Block.observer(PZ, powered=True))
    f.set((2, 0, -3), Block.piston(PZ))           # B
    f.set((2, 0, -2), Block.observer(PZ))         # O: lands at (2,0,-1) facing C's back


def install_fire_late(f):
    # cargo C still moving (A in state 1) while the observer's pulse is pending: C must miss it
    f.set((0, 0, 0), Block.piston(PX, state=1))
    f.set((1, 0, 0), Block(Kind.PISTON_ARM))
    f.set((2, 0, 0), Block.piston(PZ, moving=True))
    f.set_piston_blocks((0, 0, 0), [(2, 0, 0)])
    f.set((2, 0, 1), STONE)
    f.set((2, 0, -1), Block.observer(PZ, powered=True))


def fetch(f):
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX, sticky=True))
    f.set((2, 0, 0), STONE)                       # pulled to (1,0,0)


def drop_glazed(f):
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX, sticky=True))
    f.set((1, 0, 0), GLAZED)                      # pushed to (2,0,0), cannot be pulled back


def drop_stone(f):
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX, sticky=True))
    f.set((1, 0, 0), STONE)                       # pushed to (2,0,0), pulled back to (1,0,0)


def fetch_piston(f):
    # "remove": sticky S extends into air and pulls a resting cargo piston back toward itself
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX, sticky=True))
    f.set((2, 0, 0), Block.piston(PZ))            # cargo piston, pulled to (1,0,0)


def pull_pulse(f):
    # a sticky pull moves an observer; the pulled observer pulses at its new cell and fires P
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX, sticky=True))
    f.set((2, 0, 0), Block.observer(PZ))          # pulled to (1,0,0), then faces (1,0,1)
    f.set((1, 0, 1), Block.piston(PZ))            # P, fires after the pull
    f.set((1, 0, 2), STONE)


def install_sticky_race(f):
    # like install_fire but A is sticky: at tick 2 A retracts (pulling C back) while C wants to fire
    install_fire(f)
    f.set((0, 0, 0), Block.piston(PX, sticky=True))


def install_sticky_held(f):
    # sticky installer held extended one tick longer by a second pulse (stage 2): it retracts at
    # tick 3 while C is firing (immovable), so the pull fails and C is dropped in every order
    install_sticky_race(f)
    f.set((0, 4, 0), Block.observer(NY, powered=True))
    f.set((0, 3, 0), Block.piston(NY))            # D
    f.set((0, 2, 0), Block.observer(NY))          # lands at (0,1,0) facing S's side at tick 0


def inhibit(f):
    # AND-NOT: S pushes observer W one cell; W then faces OUT's back and fires it (OUT pushes stone)
    f.set((-1, 0, 0), Block.observer(PX, powered=True))
    f.set((0, 0, 0), Block.piston(PX))           # S
    f.set((1, 0, 0), Block.observer(PY))         # W, pushed to (2,0,0), then faces (2,1,0)
    f.set((2, 1, 0), Block.piston(PY))           # OUT
    f.set((2, 2, 0), STONE)                      # pushed to (2,3,0)


def inhibit_blocked(f):
    # same, with a blocker in W's destination: S's push needs 2 blocks > PL1, fails; no output
    inhibit(f)
    f.set((2, 0, 0), STONE)


def inhibit_blocked_held(f):
    # blocked S under steady power (redstone block beside it): does the angry S retry every tick?
    inhibit_blocked(f)
    f.remove((-1, 0, 0))
    f.set((0, -1, 0), Block(Kind.REDSTONE_BLOCK))


def fanout(f):
    # observer pulse hard-powers a stone; the stone powers the 4 pistons around it (backs to it)
    f.set((0, 0, 0), Block.observer(PX, powered=True))
    f.set((1, 0, 0), STONE)
    f.set((1, 1, 0), Block.piston(PY))
    f.set((1, -1, 0), Block.piston(NY))
    f.set((1, 0, 1), Block.piston(PZ))
    f.set((1, 0, -1), Block.piston(NZ))


def clock(f):
    # two sticky shuttles re-triggering each other (period 8): SA shuttles WA along X; WA's pulse
    # at home fires SB; SB shuttles WB along -X; WB's pulse at home fires SA (from SA's side)
    f.set((0, 0, 0), Block.piston(PX, sticky=True))   # SA
    f.set((1, 0, 0), Block.observer(PZ))              # WA: home faces SB at (1,0,1)
    f.set((1, 0, 1), Block.piston(NX, sticky=True))   # SB
    f.set((0, 0, 1), Block.observer(NZ, powered=True))  # WB: home faces SA; initial pulse


def leaploop(f):
    # CONSTRUCTION.md "leapfrog power loop": F fires P, P pushes L, L hard-powers T, T powers Q
    # from behind, Q pushes F back and pulls it again (THEORY 1.22). Expected to stall after one L push.
    f.set((0, 0, 0), Block.piston(PX))                # P
    f.set((1, 0, 0), Block.observer(PY))              # L: from (2,0,0) it faces T
    f.set((2, 1, 0), STONE)                           # T
    f.set((1, 1, 0), Block.piston(NX, sticky=True))   # Q
    f.set((0, 1, 0), Block.observer(NY, powered=True))  # F: faces P, initial pulse


GADGETS = dict(inhibit=inhibit, inhibit_blocked=inhibit_blocked, inhibit_blocked_held=inhibit_blocked_held, fanout=fanout, clock=clock, leaploop=leaploop,
               install_sticky_held=install_sticky_held, install_sticky_race=install_sticky_race, fetch_piston=fetch_piston, pull_pulse=pull_pulse, relay=relay, install_fire=install_fire, install_fire_late=install_fire_late,
               fetch=fetch, drop_glazed=drop_glazed, drop_stone=drop_stone)
SEEDS = [0, 1, 2, 5, 42]
PHASES = [0, 7, 8, 15]

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, build in GADGETS.items():
        for seed in SEEDS:
            for ph in PHASES:
                f = Flyer(phase_x=ph, phase_z=ph, rng_state=seed, push_limit=1)
                build(f)
                f.save(OUT / f"{name}_s{seed}_p{ph}.flyer")
    print("written", len(list(OUT.glob("*.flyer"))))
