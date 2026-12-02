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
