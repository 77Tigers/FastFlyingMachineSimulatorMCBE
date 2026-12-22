# Pistons that follow every order of updates (2026-12-22, branch `piston-orders`)

**Goal (user):** the builder should make flyers like mv4, the fledger (`2p5bps_fledger_i_think.flyer`, not in the bank) and `pl7/tm_7pl_2.5bps`. One rule instead
of special cases: put glue around a piston, follow every order of updates, keep it if it always gets home. More search space first, a smarter search later.
No new kind of arrow in the graph: shoving is found by the builder itself.

## Results

| flyer | before | now, from its timing | real one | 80 cases |
|---|---|---|---|---|
| fledger, 4 segments, 2.5 bps | could not be read | **PL 9**, all seeds, 0.5 s | 9 | 80/80 |
| tm_7pl, 6 segments, 2.5 bps | could not be read | **PL 7** in most seeds, else 8 | 7 | 80/80 |
| mv4, 6 segments, 3.33 bps | no pistons at all | **PL 34** (15 to 50 s), banked | 43 | 80/80 |
| mv4, 3 segments | | **PL 37** (8 s), banked | | 80/80 |

- mv4 with 4 segments: PL 40, with 5: PL 42 (quick checks only). With 7 and 9: not finished in 170 s.
- Of the 127 small bank flyers the builder can go on from 124 (was 117). Left: tm_7pl (3 of its pistons), 2 others.
- Test graphs (the 23 of 25 that finish within 12 s, seeds 1 and 2) against the builder from before: sum of PL 667 -> 658 at 1.4 times the time, measured before the last change to the
  search; after it 616 -> 609 on the graphs that both finished within 12 s. `human12_free`: PL 12 to 13 as before, about twice the time.

## What was needed

1. **Shoving.** A pusher that is in, right behind its victim, is taken by its source, and that stroke moves the victim too. The stroke then carries both segments.
   `Role::shoves`, `Share::shoves`.
2. **What one stroke moves may touch** (`build/joints.rs`). Without this the fledger stuck at PL 11: its glue touches exactly when both are moved at once. Which
   segments and when follows from the shares of the moves, so the clash tables of a state depend on that. Segments that shove each other in a round are rejected.
3. **Power through the glue of the source** (`Atom::Through`): an observer of A faces glue of B, the segment that brings the piston. In 28 of 28 cases in the bank it
   was the source, so only that is tried. tm_7pl: PL 8 -> 7.
4. **Pistons that go along by chance** (`orders.rs`, `Part::by_chance`): one role for every way in which it can go. In mv4 four of them share the same power and
   take turns, so they need columns: the same glue for all their moves. They count as one rider per firing.
   Only used where sure pistons cannot make all moves of a segment.
5. Large graphs start from points: the shoved segment has to count there too, else shoving looks free (`human12_free` went from PL 12 to 15).
6. Steps with shoves and foreign power take about 2.7 times as long. So every builder does them in one of four turns (`Builder::rich`, `SELDOM`). With them in
   every turn the explorer (14 s, from PL 10 and 9 flyers at 2.5 bps) mostly ended at PL 8, master at 7; now it is 7 in 11 of 12 runs. Splitting the builders
   in two kinds was worse than taking turns. Making this faster in a better way is for later (Ruben).

## Mistakes that were found on the way

- `World::joined` ignored the tick for one of the two orders of its segments (`a && b || c`), so real clashes could have been missed.
- The start position gave all four pistons of an mv4 column the same firing: no problems according to the rules, but it stood still.

## The rule itself

`piston-orders check FLYER..` compares it with what the pistons of real flyers do: 8907 of 8909 in 127 bank flyers (the two are one piston pushed along by another).
`piston-orders all WORD..` lists all pistons between segments with these words. Without a spare tick (c = 4 + 2m) that takes milliseconds. With one (11, 13 ticks) the
number of working glue sets explodes: 13 words of 13 ticks did not finish in a minute. So it does **not** replace the old generator (`ways.rs`), and a search for
one move stops after `MOST` steps. At 11 ticks it missed 7 old ways; why is not known.

## Open

- **The estimate** does not know any of this. It takes words that are good without shoving (from the graph alone: fledger 10, tm_7pl 9) and finds no timing for
  mv4 (cycle 3, 1 move). So on the page these flyers only come out when the timing is theirs.
- The old special rules are all still there: the new rule is too slow for cycles with a spare tick.
- Chance pistons only as pushers and pullers that do not shove, and not next to sure ones in a column.
- mv4 with more segments is slow.

Files: `*.flyer` with the timing they were built from (`graph-construct build --timing FILE --seed N`).
