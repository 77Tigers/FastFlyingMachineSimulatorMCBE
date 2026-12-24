# Lowest push limit without observers and without lightning rods (2026-12-24)

Only redstone blocks give power here.

**Best: PL4**, `runs/pl4_12.flyer`: 12 blocks, 4 segments, 1.67 blocks per second, 80 of 80 cases clean, the same distance in all of them (1667 in 10,000 ticks).
**PL3 with a reliable speed: not found. PL2: not found.** Neither is shown to be impossible.
(The user says that humans have a PL3 one with a speed that depends on chance. It is not in the repo and I did not find it again.)

## How the PL4 one works (cycle of 6 ticks)
| segment | blocks | moves at tick | moved by |
| --- | --- | --- | --- |
| A, rear | 1 glue, 2 pushers | 2 | the puller |
| B | 2 glue, 1 redstone | 4 | a pusher of A |
| D | 1 glue, 1 pusher | 4 | the other pusher of A |
| C, front | 2 glue, 1 redstone | 0 | the pusher of D |

The puller touches both B and D, so it goes along with one of them: that one weighs 1 more.
A puller has to lose its power while it is out. With two segments nothing moves in that time, so redstone cannot do it. Here there is a third segment in front:
its redstone powers the puller and the pusher of D in the same tick, and that push takes the redstone away. So the puller comes back and pulls A.
The redstone of B does the same for both pushers of A.

## Why not PL3 yet
Only one segment is too heavy: B, with the puller, is 4. B needs two glue to have its redstone beside the pusher that pushes it, and the puller touches B because the
rear has its glue between the two pushers. If D always took the puller, all would be 3, but which one takes it is chance.

## What was tried
- PL3, solver (`redstone.py`, `five.py`; box of 3 x 3 x 6, 1 move per cycle, only the pistons and rules of `exact_layout.py`): no flyer in that box with 3 segments and a cycle of 6 (even ticks) or
  7 (all ticks, pistons out for up to 2 ticks longer). 4 segments, cycle 6: 21 sets of words and glue out of 40 were shown to have none, the others were not finished. 6 segments (2 2 4 4 4 0): no answer in 270 s each.
- PL3, every arrangement of slime, honey, redstone and pistons facing +x (plain) or +x, -x (sticky), all retracted at the start: 6, 7 and 8 blocks in 3 x 2 x 2, 6 and 7 blocks in 4 x 2 x 2: none.
  Each was run once with one order of updates, so one that flies only sometimes can be missed.
- PL3, random changes that start from the PL4 and PL5 ones (`mini slim`), and several small engines beside each other (`mini pack`): none.
- PL2: 7 blocks in 3 x 2 x 2 and 6 in 4 x 2 x 2 the same way, and a minute of random changes: none. See also `pl2_flyer_20261207`, which looked for PL2 much longer, with observers too.

`mini.rs` treats the flyer as if it were in one chunk. The flyers in `runs` were checked with the real simulator.

## Files
`mini.rs` (`rustc -O mini.rs`), `redstone.py`, `five.py`: searches. `save.py`: text to .flyer. `count.py`, `scan.py`: blocks per kind. `cases.py`: distances of the 80 cases.
`runs/pl5_10.flyer`: 10 blocks, 3 segments, PL5, the same distance in all 80 cases, but 32 of them have failed extensions, so it is not clean.
