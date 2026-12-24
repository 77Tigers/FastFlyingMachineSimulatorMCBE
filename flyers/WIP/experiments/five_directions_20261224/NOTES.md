# Five directions (2026-12-24, 14:13 to midnight)

**Goal (user):** split the time about evenly over the five directions, more for the promising ones. Think a lot per minute. Branch `five-directions`.

1. **Why speed costs push limit.** The lightest segment, pair and three that can do their jobs, for 3 and 3.33 bps. A floor, or what the back of a lighter flyer looks like.
2. **A different back for PL14 at 3.33 bps.** Not the loop of three pushes, which weighs 43.
3. **One piston that moves two segments at once.** Where does it save push limit?
4. **Cut and join at every speed** (3.57 to 4.4 bps), also PL18 at 3.57 bps.
5. **The smallest flyer at each speed**, in blocks.

## Rules

- Rows of the table one at a time, about 45 minutes each; what comes up in between is one line under Later.
- Searches in the background, 10 to 15 minutes each, half of the cores; think in the meantime. No subagents.
- Bank after the 80 cases whatever is a record, smaller or a new graph within PL+2. Never edit the simulators. No merge into master without the user.
- Commit after every row.

## Table

| Direction | Question | Status |
| --- | --- | --- |
| 1 | What does one segment cost at least, by what it has to do? | open |
| 5 | The smallest flyer per speed: what is in the bank, then `small.py` for every speed | todo |
| 3 | Which flyers have fewer pistons than 2v / (5 - v), and what does it cost them? | todo |
| 4 | Cut and join the best flyers from 3.75 to 4.4 bps | todo |
| 2 | Every small back with its price, only the light ones built | todo |

## 1. Why speed costs push limit

`tools/chain_floor.py MOVES CYCLE` asks the solver for the lightest *endless chain*: all segments the same, each a bit later (`--lag`) and further on than the one before, and pushed by
the next one. All segments then weigh the same, so there is nothing to balance. m = moves per cycle of 2m + 4 ticks.

**The front of a flyer costs 2m + 2 * (m / 4, rounded up).** Exact for one layout (sheets right behind each other), found and built up by the solver for m = 3 to 8:

| m | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- |
| bps | 3 | 3.33 | 3.57 | 3.75 | 3.89 | 4 |
| lightest chain | 8 | 10 | 14 | 16 | 18 | 20 |
| lowest PL | 10 | 15 | 19 | 22 | 27 | 30 |

Every segment is a flat sheet: one block of glue per piston, and for every four pistons a block of power between them with a block of glue that holds it (for m = 4 a plus). The pistons sit
between two sheets. They ride with the front one until they fire, two moves later the back one is right behind them and takes them along. All m pistons are
powered all the time; which one fires is up to the order of updates, and as the sheet then moves the others have to wait. So per move: 1 piston, 1 glue, 1/4 power, 1/4 glue to hold it = 2.5.

**The loop at the back costs about 3m + 4.** In the chain each segment lies 2 blocks further back than the last one was. A loop has to come out m blocks further
forward after going once around the cycle, with (m + 2) / 2 segments. So each segment has to reach back about 4 blocks, and needs a second sheet there that carries the pistons: half a block per move if a row of glue has a
row of pistons on both sides. 1.5m for its own sheet, 0.5m for the second one, 4 to reach it, m pistons: 3m + 4. That is 16, 19, 22, 25, 28, 31, 34 for m = 4 to 10. The best flyers have
15, 19, 22, 27, 30, 35, 38: up to 3.75 bps they are there, **above that there are 2 to 4 to gain**.

## Later

