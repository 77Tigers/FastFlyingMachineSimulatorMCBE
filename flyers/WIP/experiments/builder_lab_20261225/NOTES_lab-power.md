# lab-power: power at the wrong time

2026-12-25, from 03:15. Errors are one standard error, weights are per segment, builds of 2500 steps unless it says otherwise. "Three cores" are five_segments, six_segments and mmwmmw_core (all 3.33 bps).

## Where power hurts (upper bounds: a part of the rule left out, those flyers do not fly; three cores, 20 seeds)

| Power does no harm to a piston that | gain |
| --- | --- |
| has to retract | +0.03 +- 0.05 |
| **is a pusher that waits right behind the block that it will push** | **-1.21 +- 0.39** (-0.44, -1.51, -1.67) |
| is a pusher that waits somewhere else | -0.16 +- 0.17 |
| is a puller that waits right in front of its block | -0.08 +- 0.09 |
| is a puller that waits somewhere else | -0.07 +- 0.29 |
| all of them | -1.51 +- 0.13 |

So it is one case. And in 799 of 807 wrong moments counted in such flyers the power is a block of the victim itself, and another *pusher* (of another column) moves the victim at that tick; only 24 of them beside a puller. The
piston would do the work of the other one: two columns with the same power are really one column, in which everyone must be able to take every turn.

## Follows from that

- The price of the rule is that a segment that powers its own pushers must have them in one column. Flyers that keep to that are lighter: the lightest quarter of 48 builds has fewer and larger columns, and fewer power blocks (2.5 against 3.2).
- The builder chose the shares evenly among those that have the first move: a column of all four pushers in 1 of 8 cases.
- **Large columns first** (every column more is W times less likely): see below.
