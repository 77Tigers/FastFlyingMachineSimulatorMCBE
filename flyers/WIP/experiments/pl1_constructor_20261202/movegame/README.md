# PL1 move game (2026-12-02)

The PL1 move law, proved in Lean for any facings (`formal/Formal/PL1/Move.lean`, `turn_step1`):
one piston turn moves at most one block one cell, pushed by the extending piston just behind it
or pulled by the retracting sticky piston two cells ahead. The *move game* keeps only that law
and relaxes power, timing and arms: moves are instantaneous and any piston may act at any time.
Two variants:

* **relaxed** (default): a sticky piston may push and leave the block (a "drop"). The real sim
  allows this when the pushed block is immovable or gone at the retraction, e.g. it is a piston
  that is already extending (`../README.md`, gadget `install_sticky_held`).
* **strict** (`--strict`): a sticky piston only pulls and a plain piston only pushes (a short
  pulse on a sticky piston with a block in front pushes it and pulls it straight back).

`movegame.py KINDS W H [--strict]` enumerates every placement of the given blocks in an X span
`W` and lanes `Y in [0, H)` (one Z layer), and decides exactly whether some cycle of moves
returns to the same shape shifted +1 in X (strongly connected components plus a potential
check, then a shortest witness). `mindrops.py KINDS W H` finds the cycle with the fewest drops.
Kinds: `P` +X piston, `Q` sticky -X, `U`/`D` sticky +Y/-Y, `u`/`d` plain +Y/-Y, `O` anything
else (a power source). Each run takes seconds to a few minutes.

## Results

| blocks | box (W x H) | variant | advancing cycle? |
| --- | --- | --- | --- |
| `PQ` | 3 x 1 | any | yes (the inchworm) |
| `PQO` | 4 x 1 | relaxed | no (the X-only theorem) |
| `PQOU`, `PQOD`, `PQOUU` | 4 x 4 | relaxed | no (opposite sideways pistons are needed, as `pl1_needs_opposite` says) |
| `PQOUD` | 3 x 4 | relaxed | no |
| **`PQOUD`** | **4 x 4** | **relaxed** | **yes: 13 moves per +1, at least 4 drops** |
| `PQOUd`, `PQOuD`, `PQOud` | 4 x 4 | relaxed | no |
| `PQOUD`, `PQOUd`, `PQOuD`, `PQOud`, `PQOUu`, `PQODd` | 4 x 4 | strict | no |
| `PQOUD`, `PQOUd`, `PQOud` | 5 x 4, 4 x 5 | strict | no |
| `PQOUDu`, `PQOUDd`, `PQOUud`, `PQODud`, `PQOUUD`, `PQODDU`, `PQQOUD`, `PPQOUD`, `PQOUDO` | 4 x 3 | strict | no |
| `PQOUDu`, `PQOUDd`, `PQOUud` | 4 x 3 | relaxed | no (box too small) |
| `PQOUDO` (two power blocks) | 4 x 4 | relaxed | no |

The 5-block witness (`python movegame.py PQOUD 4 4` prints it one lane lower), absolute coordinates `(x, y)`:
start `D(0,3) O(3,3) P(0,1) Q(2,2) U(1,1)`;

1. P pushes U (1,1)->(2,1)
2. D pulls P (0,1)->(0,2)
3. Q pulls P (0,2)->(1,2)
4. U pushes Q (2,2)->(2,3) *(drop)*
5. Q pulls D (0,3)->(1,3)
6. U pulls Q (2,3)->(2,2)
7. P pushes Q (2,2)->(3,2)
8. Q pulls P (1,2)->(2,2)
9. U pushes P (2,2)->(2,3) *(drop)*
10. P pushes O (3,3)->(4,3)
11. U pulls P (2,3)->(2,2)
12. Q pushes P (2,2)->(1,2) *(drop)*
13. D pushes P (1,2)->(1,1) *(drop)*

end `D(1,3) O(4,3) P(1,1) Q(3,2) U(2,1)` = start + (1, 0). Each drop is followed at once by a
move that makes the pushed block immovable or takes it away (it fires, or another piston moves
it), which is exactly the real-sim hold trick.

## What it means

* The Lean necessary conditions for a PL1 flyer (a `+X` piston, a sticky `-X` piston, a power
  source, two opposite sideways pistons) are **tight for movement**: those five blocks suffice.
  So the remaining PL1 case cannot be closed by row/closure (movement) arguments; a proof of
  impossibility must use power and timing.
* Without drops nothing flies in the boxes tried. Conjecture: **every PL1 flyer needs drops**
  (a sticky piston whose retraction fails to pull back the block it pushed). If true this is a
  movement-level theorem worth proving in Lean.
* **Real sim:** the skeleton runs with power injected from outside (17 pulses per period: 13
  fires and 4 holds for the drops; 44 ticks; 20/20 seeds and phases, 3 periods;
  [skeleton/README.md](../skeleton/README.md)). `formal/Formal/PL1/Five.lean` proves fewer
  than five blocks never fly, so five is exactly the movement minimum.
* Not yet done: power. One observer moving once per period cannot fire 13 piston cycles, so a
  real flyer needs a power layer (more observers, or redstone blocks whose adjacency changes as
  the skeleton moves), which needs more blocks and more moves.
