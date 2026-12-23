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
| mv4, 3 segments: one half of the PL34 one, which is two flyers without an arrow between them (PL33 and PL34) | | **PL 33**, banked | | 80/80 |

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
4. **Pistons that go along by chance**: one role for every way in which it can go. In mv4 four of them share the same power and take turns, so they need
   columns: the same glue for all their moves. They count as one rider per firing. They are on a par with sure ones.
5. Large graphs start from points: the shoved segment has to count there too, else shoving looks free (`human12_free` went from PL 12 to 15).
6. Steps with shoves and foreign power take about 2.7 times as long. So every builder does them in one of four turns (`Builder::rich`, `SELDOM`). With them in
   every turn the explorer (14 s, from PL 10 and 9 flyers at 2.5 bps) mostly ended at PL 8, master at 7; now it is 7 in 11 of 12 runs. Splitting the builders
   in two kinds was worse than taking turns. Making this faster in a better way is for later (Ruben).

## Mistakes that were found on the way

- `World::joined` ignored the tick for one of the two orders of its segments (`a && b || c`), so real clashes could have been missed.
- The start position gave all four pistons of an mv4 column the same firing: no problems according to the rules, but it stood still.

## The rule itself

`behaviours.rs` is the only description of what a piston does. The first version (`orders.rs`, gone) decided for every place whether it has glue, and the number of
sets exploded with many different words, so it stopped after a number of steps and was only a fallback. Now the search decides only what the piston does at each
tick (stay, go, or either when the order decides) and keeps what that takes: one of these places has glue, none of those has. `column.rs` then finds the glue.

- Same behaviours as the first version for the words of the fledger, tm_7pl, mv4, and for sets of 4 to 11 words of 9 to 12 ticks, 2 to 28 times faster. The
  only difference (13 ticks): the first one also had pistons that shove only now and then, which the victim cannot count on.
- `graph-construct known` on the bank: all 23925 pistons of the flyers that it finished within 15 s each do something that it has. The largest ones are not checked.
- The plan for mv4 takes 28 ms instead of 476, a build 3.5 s instead of 27, but gives PL 38 instead of 36 with seed 1 (seeds 2 to 5: 35, 34, 35, 35 in 5 to 18 s). Others: PL as before or one lower or
  higher (hexagon_skip_333 26, 25 -> 25, 23; pull_twice_mmwmmw 18, 17 -> 18, 18).
- A piston that goes in several ways may be brought by several segments. To have one entry for each of those roles made 2824 pistons per segment of mv4 instead of 8.
- An arrow with a fixed number of moves could have pistons for moves that then leave the rest to nobody. Those are left out of the plan: with them tm_7pl reached PL 7
  in 6 of 32 seeds, without in 12, as with the first version.

## Open

- Two segments can both bring a piston (in the bank: mv4, and `ab_push_pull_7body`, where both move at the same tick). The page shows the average of a run (0.48 and
  0.52), and such a graph cannot be built from. Giving the whole move to the most frequent one was tried and taken back (Ruben: not pretty). Now such a graph has a dot, see below.
- mv4 with more segments is slow.

The estimate knows all of this since the evening of 2026-12-22: [estimate_20261222](../estimate_20261222/NOTES.md).

Files: `*.flyer` with the timing they were built from (`graph-construct build --timing FILE --seed N`).

## Dots: pistons that any of several segments may bring (2026-12-23)
Ruben's idea ("ghost node"), after discussion. A dot is a node but no segment. Segments have a line to it, arrows come from it like from a segment, with a
kind and a number of moves. It means "may": the builder can use all of those segments or only some. Every arrow still has one source.

- **Reading a flyer**: per move of a segment, who brings its piston under every order of updates (`Timing::of`), or who did so in the run (`cycle.js`). If several can, that move
  comes from a dot. Of 139 bank flyers up to PL39 five have one: three mv4, `ab_push_pull_7body` and `mixed_screw_pl17`. The others read as before. All five can be built from now:
  `ab_push_pull_7body` went from PL34 to 18 in 2 s from its own graph (not a record: the bank has PL11 at 3 bps).
- **Estimate**: arrows from one dot share its moves (`Search::pools`). There are many ways to share them out and the first found is seldom the best, so each timing compares them
  (`reshare`). It is not perfect: of 135 graphs with 1 to 4 dots added, 17 got lighter and 5 got heavier, though the segments could do as before.
- **Cost** (12 graphs, 2 seeds each): builds take 12% longer with 1 to 3 dots, PL sum 311 without, 315 and 316 with. Estimates take about 10 to 20% longer. Without dots all is as it was:
  108 estimates are the same.

## Flyers that did not fly (fixed 2026-12-23)

Half of the builds of tm_7pl's timing (20 of 40 seeds) did not fly: two or more pistons without power. An observer can power pistons through glue of another segment. Only those pistons
kept that glue, not the observer, so when they went and the observer stayed (another piston pushed it), the glue could go. The observer still counted as power for the next piston. Now a
power block keeps the glue that it powers through, of whatever segment (`Builder::needed`): 0 of 40 fail, and PL8 comes out 16 times instead of 11.
