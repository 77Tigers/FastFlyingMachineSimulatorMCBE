# lab-tricks: what is missing in the search space?

2026-12-25, 00:55 to 02:40. **Answer: next to nothing that makes flyers lighter.** No trick was better at the same CPU time, so none is in the builder. Only a fix of `graph-construct fuzz` is.

Errors are one standard error, weights are per segment. "6 graphs" are the small ones of `graphs/` (five_segments, mmwmmw_core, ring8, seven_segments, six_segments, wave7), 30 seeds of 2500 steps, unless it says otherwise.

## The list

| What the simulator can do and the builder does not | How much it brings |
| --- | --- |
| A power block as a part of the bar of glue (what is behind takes along what is in front) | solver: nothing. Built right: +0.05 +- 0.20 (12 graphs, 6 seeds), time x0.96 |
| Pistons back to back: a sticky one pushes a pusher along, which needs no glue then (in the human PL7 flyer) | solver: nothing near finished flyers. Built right: +0.25 +- 0.13 on 6 graphs, but -0.12 +- 0.05 on three small ones at 2.5 and 3 bps (40 seeds) |
| Pistons that push each other along, only the room (no glue saved) | +0.04 +- 0.11 (12 graphs, 6 seeds) |
| A power block that touches glue of others while both move (also in that flyer) | at most: -0.01 +- 0.12, on small ones -0.02 +- 0.04. Its extra load was not even counted |
| Glazed terracotta, a third material | with as many materials as you like: +0.10 +- 0.18 (12 graphs, 6 seeds). Solver with terracotta: nothing |
| Glass as a block of its own; another power block for each role of a piston in a column | solver: nothing |
| Power through glue of others in every turn, not 1 in 4 (`tricks/power_through_others_always.patch`) | same steps -0.24 +- 0.09; **same CPU time +0.14 +- 0.06** (40 seeds), so no. On the three small ones -0.14 +- 0.03 with time x1.31 at the same steps |
| Power through the glue of any segment, not only of the one that brings the piston | -0.18 +- 0.15 at the same steps, time x2.9 |
| A push from behind and a pull from the front at one block of glue | the builder does that already: glue that is there costs nothing |
| One stroke that moves two whole segments | the builder does that (shoves), pushes only |

Not measured: smooth stone, two shots of one piston powered by two blocks (no graph here has time for two shots), one stroke that moves some blocks of another segment, two pushers in one lane with one pushing through the other
(only possible if their order is fixed, which a column does not have). The observer in front of a piston is a gap in the physics, but the builder never makes it.

## The solver

`tricks/exact_tricks.py` is `tools/exact_layout.py` with a switch for each trick, `tricks/measure.py` asks it. One or two segments of flyers from builds with 5000 steps, 1 or 2 blocks of room: the fewest blocks without tricks,
then whether any trick (or all at once) saves one more. **Of 52 questions 32 got an answer (28 different ones, 14 flyers of 8 graphs), and no trick saved a block in any**; 20 took too long. So
nothing is said about mmwmmw_core, wave7, mv4 and the 4.00 bps loop, nor about changes that need more room. Five whole flyers of two to four segments got no answer either.

## How much could any trick bring?

The builder with a whole rule left out (`tricks/rules_left_out.patch`, environment variable LAB; all patches here are for the commit where this branch began). These do not fly. 20 seeds, same steps:

| Left out | 6 graphs | five_segments, six_segments (3.33 bps) |
| --- | --- | --- |
| power at the wrong time does harm (7) | -1.95 +- 0.51 | -1.25 +- 0.19, -1.64 +- 0.35 |
| pistons are in the way of each other (8; many then are in one place) | -3.88 +- 1.32 | -3.22 +- 0.19, -5.34 +- 0.30 |
| blocks of two segments are in the way of each other (9) | -0.81 +- 0.30 | -0.15 +- 0.23, -0.23 +- 0.30 |
| glue is only taken along by what is behind a power block (3; 12 graphs, 6 seeds) | -0.89 +- 0.20 | -1.07 +- 0.29, -0.42 +- 0.45 |

So at 3.33 bps glue against glue costs nothing; a trick would have to be about power at the wrong time or room for pistons.

## The human flyer

`flyers/bank/pl7/tm_7pl_2.5bps` weighs 35 in all with two of these tricks and stone. The builder gets 38 at best for the same graph (40 seeds of 2500 steps), with pistons back to back 36, and PL7 in 2 of 40 instead of 0.

## Notes

- 6 seeds of all 12 graphs have an error of 0.1 to 0.2 per segment, too much to see a trick. The 6 small ones with 30 seeds take as long and are better. "Relays in every turn" looked good twice at the same steps, and only the same CPU time showed that it is not.
- `fuzz` said "accepted but does not fly" for 21 of 137 accepted changes of flyers of 30/11 bps and 3.33 bps: the loads from before the change were used as the push limit. Fixed, then 0.
- Ugly: `rich` means two things that have nothing to do with each other, "only shares that shove" and "also power through glue of others". Always on, it made a ring of four at 2.5 bps 2.3 heavier, as then it shoves all the time.
- Ugly: `Builder::remove` returns false when two materials are not enough, and most callers ignore that. `read` (known.rs) seems to take over a real flyer without looking whether its blocks clash (not looked into): from `tm_7pl_2.5bps`, with pistons back to back, it went on with a power block that
  touches glue of another segment and gave a flyer with 1 problem. Without that patch that segment is built anew.

## Next, in this order

1. Power at the wrong time (rule 7): look at which power block has to be apart only because of one tick, and what could shield it.
2. Pistons back to back only for 2.5 bps, or only at the end of a build.
3. The two meanings of `rich` apart, with a rate of its own each (for `lab-when`).
