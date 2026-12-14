# PL1 construction side: pulse ledger and what it rules out (2026-12-02)

Items refer to [CHECKLIST.md](CHECKLIST.md) part 3; rule facts are in [THEORY.md](THEORY.md).

## 3.1 Pulse ledger of the 5-block skeleton

From `skeleton/drive.py` (the same for every seed and phase; logical coordinates, before the
move). "Stage" is the power stage at which the piston must be powered; the period is 44 ticks.

| stage | piston (cell) | role | move |
| --- | --- | --- | --- |
| 0 | P (0,1) | fire | push U (1,1)->(2,1) |
| 4 | D (0,3) | fire | pull P (0,1)->(0,2) |
| 8 | Q (2,2) | fire | pull P (0,2)->(1,2) |
| 12 | U (2,1) | fire | push Q (2,2)->(2,3), drop |
| 14 | Q (2,3) | fire | pull D (0,3)->(1,3) |
| 14 | U (2,1) | hold | keeps U extended while Q fires |
| 18 | U (2,1) | fire | pull Q (2,3)->(2,2) |
| 22 | P (1,2) | fire | push Q (2,2)->(3,2) |
| 26 | Q (3,2) | fire | pull P (1,2)->(2,2) |
| 30 | U (2,1) | fire | push P (2,2)->(2,3), drop |
| 32 | P (2,3) | fire | push O (3,3)->(4,3) |
| 32 | U (2,1) | hold | |
| 36 | U (2,1) | fire | pull P (2,3)->(2,2) |
| 40 | Q (3,2) | fire | push P (2,2)->(1,2), drop |
| 42 | D (1,3) | fire | push P (1,2)->(1,1), drop |
| 42 | Q (3,2) | hold | |
| 44 = 0' | P (1,1) | fire | next period |
| 44 = 0' | D (1,3) | hold | |

**Demand: 17 pulses per period at 13 different (stage, cell) pairs. Supply: 1** (O moves at
stage 32, so it pulses at stage 34, at (4,3) + its facing).

## 3.6 / 3.7 Copies of the skeleton cannot power each other (dropped, by counting)

Every copy of the skeleton carries one observer that moves once per period, so `k` copies
supply `k` pulses per period and demand `17k`. Whatever the offsets, copies replace at most one
pulse in 17 (`skeleton/TWO_COPY.md` realises exactly that one). Rings of copies do not change
the ratio. **Power has to come from amplification** (shuttles, fan-out or permanent sources),
which needs extra blocks that the skeleton carries.

## 3.5 A redstone block in place of the observer

Replacing O by a redstone block R (same cells), the pistons next to R during the period are
(from the move sequence): Q after action 4 (at (2,3)) until action 6, and Q again after action
7 (at (3,2)) until R moves at action 10; P touches R after action 9 but faces it (unpowered).
So R would power Q at stage 14 (exactly when action 5 needs Q to fire) and at stage 24 (two
stages before action 8 needs it). But a powered state-2 piston never retracts (THEORY 0.4), so
Q stays extended until R moves: Q's retraction (the pull of action 5) waits until action 6
moves Q away, which needs Q to be retracted first. **The skeleton as is does not work with R**;
a redstone design needs R to move right after each piston it fires. In the skeleton R moves once
per period, so it releases at most one held piston per period. Each R move is itself a piston
cycle (so needs power), which brings back the same amplification question: one R move can
release (stage `t+1`, R moving) and fire (stage `t+2`, R's new neighbours) up to 10 pistons,
so R is a fan-out source, but only for pistons that sit next to R's path.

## 3.8 Size estimate for a self-powered machine (sketch)

Skeleton rates: 5 blocks, 13 moves, 17 pulses, 44 ticks per cell, so per block about 2.6
moves, 3.4 pulses and 9 ticks. Add `m` clocks (THEORY 1.4: two sticky pistons and two
observers feeding each other, 2 spare pulses per 8 ticks while running):

* demand ~ 3.4 (5 + 4m) = 17 + 13.6 m pulses per cell;
* period ~ 9 (5 + 4m) ticks if moves are done one at a time;
* supply ~ m (period / 4) = 11 m + 9 m^2 pulses per cell (less: a clock cannot run while it is
  being carried, since pistons in states 1-3 are immovable).

`m = 1` gives 20 < 30.6, `m = 2` gives 58 > 44. So by counting, a self-powered machine needs
**at least about 13 blocks** (5 + 2 clocks), and realistically 20-30 once the clock outputs are
routed (a clock fires fixed cells next to itself, but the skeleton's pistons move relative to
it during a period, so each output needs a relay or a fan-out stone placed on the piston's
path). This is also why the movement searches in boxes of at most 6 x 4 or 5 x 5
(`movegame/README.md`) cannot find one: the machine does not fit.

## 3.9-3.12

* **3.9 fixed-order driver:** not needed yet. All skeleton runs so far behave the same for every
  seed and phase, and no design depends on a particular order. Dropped until one does.
* **3.10 angry exception:** dropped. It needs a chunk boundary between the moving piston and its
  mover (THEORY 0.6). A flyer's position relative to chunk boundaries changes every cell, so a
  periodic machine could use it at most once per 16 cells, not once per period.
* **3.11 Java-style constructor:** the Java machine is a register machine plus a recursive arm;
  its gadgets (relay, install+fire, fetch, drop, AND-NOT, fan-out, clock) all work here
  (`README.md`). Its size is hundreds of blocks or more and its period thousands of ticks. It
  is the existence route of last resort: it does not need the small-box searches to succeed.
* **3.12 verification:** no candidate yet.

## 3.4 Fan-out through a stone on the skeleton (dropped for the current schedule)

A pulse into a stone powers every piston next to the stone at the same stage, so fan-out only
helps where the ledger (3.1) needs several pistons at one stage: stages 14 (fire Q(2,3), hold
U(2,1)), 32 (fire P(2,3), hold U(2,1)), 42 (fire D(1,3), hold Q(3,2)) and 44 (fire P(1,1), hold
D(1,3)). In each pair the held piston has just pushed the fired one, so the only cell next to
both is the held piston's arm ((2,2), (2,2), none at all for D(1,3)/Q(3,2), (1,2)). No stone fits
in 2D or 3D. Every other stage needs one piston. So fan-out needs a re-timed schedule in which
independent moves fire at the same stage, and a stone placed next to both pistons at that
stage, which is a new design, not a patch.

## Bounds that any self-powered design must respect (THEORY 1.14, Lean `SpeedObs.lean`)

With observer power only, every block needs one forward move per cell, each move a cycle, each
cycle a pulse, and only observer moves make pulses. So a design with `K` pistons and `O`
observers needs at least `K` observer shuttles per cell (pulse surplus +1 each) on top of one
cycle per block, i.e. at least `2N - O` cycles per cell, plus one pulse per hold. For the
skeleton plus `m` shuttle units (one sticky piston and one observer each): `K = 4 + m`,
`O = 1 + m`, so at least `9 + 3m` cycles and `13 + 3m` pulses per cell (with the 4 holds; the
skeleton itself uses 13 cycles and 17 pulses). The
speed is then far below 1 bps; speed is not the issue, the geometry of where pulses land is.

## Design rules from THEORY 1.15 / 1.16 (2026-12-02, paper proofs)

* **A piston is never powered from its front cell** (`pistonPowered` skips `e = d`). So a
  piston never pushes the block that powers it in that tick. In particular **an observer is
  only ever pushed by a piston that another source fired** (another observer, a permanent
  source, or a hard-powered solid). Pulls of an observer have no such restriction.
* **One observer is not enough** (1.15, every order): with a single observer as the only power,
  it is never pushed, each pull of it pays for one extension, and the rear never advances.
* **One redstone block or rod with a single `-X` piston is not enough** (1.16, one chunk).
* **No self-firing shuttle.** A sticky piston `S` shuttling an observer `W` that also fires `S`
  is impossible on the push side: `W` sits in front of `S` when `S` must be powered. The `clock`
  gadget (README) works because its two shuttles fire each other's pistons, and that is the only
  shape: shuttle units come in cross-firing pairs, or are fired by a skeleton observer.
* **Consequence for 3.3 (skeleton + one shuttle unit).** The skeleton's observer `O` is pushed
  once per period (stage 32, by `P` at (2,3)), so `P` must be fired at stage 32 by the shuttle
  observer `W` from a non-front side of `P`: `W` at (1,3), (2,2), (2,4) or `P +- Z` at stage
  32 with a pending pulse, i.e. `W` finished a move in tick 31. Symmetrically the shuttle
  piston `SW` pushes `W` only when fired by `O` (`W` is in front of `SW` at that power stage),
  so `O` must fire `SW` once per push of `W`, while `O` itself moves only once per period (and
  pulses once). So with one unit, `W` is pushed at most once per period and gives at most two
  pulses (push and pull back): with `O`'s one pulse spent on `SW`, the supply is 2 against a
  demand of 17 (with the current skeleton schedule, where `O` moves once per period). One unit
  cannot close the skeleton's ledger; cross-firing pairs (clocks) are needed.
* **Lead: clock pairs as the power supply.** The `clock` gadget (period 8) makes one spare pulse
  per firing, two per 8 ticks, always at the same two cells relative to the clock (the
  observers' out positions). The skeleton needs 17 pulses per 44 ticks (about 3.1 per 8 ticks)
  at 13 different (stage, cell) pairs, and the clock must itself travel +1 per period (its 4
  blocks need forward moves, i.e. more cycles and pulses). So at least two clock pairs, and the
  skeleton's pistons must come to the clocks' spare cells at the right stages (or relays carry
  the pulses there). Next: list, for each of the 13 skeleton demands, which clock spare cell
  could serve it without being in front of the target piston.

## Design rules from THEORY 1.19-1.21 (2026-12-02)

* **One power-emitting block is never enough, whatever else the machine holds** (1.19 any
  pistons, 1.20 with solids; proved for token-free runs, every order still open, THEORY 1.17). Reason: the source is never
  pushed, and every pull lands it at most one cell ahead of where it stood when it powered the
  puller. So fan-out through stone does not rescue a single source.
* **The leading source must be pushed** (1.21). With several sources, the largest X any source
  has reached rises only when a source is pushed `+X` by a piston that *another* source fired
  (a pulled source lands at most at the X of the source that fired its puller). So a flyer's
  sources leapfrog: the front one is pushed forward by a piston that a rear one fires, forever.
  A design must name, for each period, which source is pushed by which piston fired by which
  other source. A pushed source lands at most 3 cells (direct power) or 4 cells (through a
  solid) ahead of the source that fired the pusher.

## Lead: a leapfrog power loop (2026-12-02, paper + real-sim gadget `leaploop`)

THEORY 1.22 says a two-emitter flyer pushes the leader `L` (fired by the follower `F`) and pulls
`F` (by a `-X` piston that `L` powered). Without a solid the four blocks `P`, `Q`, `L`, `F`
cannot close this loop (1.22: `L` lands at `P + 2X`, which is never next to `Q = F + X`). With
one solid `T` it closes. In the plane `z = 0` (X right, Y up):

| block | cell | role |
| --- | --- | --- |
| `P` | (0,0) | `+X` piston, plain, pushes `L` |
| `L` | (1,0), pushed to (2,0) | observer facing `+Y`: from (2,0) it faces `T` |
| `T` | (2,1) | solid, hard-powered by `L`, powers `Q` from behind |
| `Q` | (1,1) | sticky `-X` piston |
| `F` | (0,1) | observer facing `-Y`: faces `P` |

Cycle: `Q` retracts and pulls `F` from (-1,1) to (0,1); `F` pulses into `P`; `P` pushes `L` to
(2,0); `L` pulses into `T`, which powers `Q`; `Q` extends and pushes `F` back to (-1,1); `Q`'s
power ends after one stage, so it retracts and pulls `F` again. As written it stalls after one
push of `L` (the second firing of `P` finds (1,0) empty). **Real sim (gadget `leaploop`, 20/20
seeds x phases, one action sequence, 14 ticks):** `P` extends at tick 0 pushing `L`, `Q` extends
at 2 pushing `F`, `P` retracts at 2, `Q` retracts at 4 pulling `F`, `P` fires again at 6 with
nothing in front, retracts at 8, then nothing: exactly the predicted loop and stall. To fly, `P`, `Q`, `T` and `F` must also
move `+1` per cycle, which is the skeleton problem again (3.3). The loop is a starting point for
hand design: every extension in it is fired by a pulse that lands on a non-front side, as the
Lean rules (`pl1_leapfrog`, `pistonPowered`) require.
