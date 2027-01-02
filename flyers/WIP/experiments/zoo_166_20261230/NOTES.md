# Graphs at 1.66 bps, as different as possible

30 December 2026. Ruben's challenge: varied graphs (long chains, large forks, unconnected parts), and for each the fewest blocks in all segments together and, apart from that, the lowest PL. The point is a better builder.

[zoo.py](zoo.py) has the graphs, [run.py](run.py) builds them for each aim (the aims `total` and `light` need a test build with [light.diff](light.diff): TOTAL=1 fewest blocks, LIGHT=2 as many segments of at most 2 blocks as possible). [versus.py](versus.py) and [knobs.py](knobs.py) compare builders on the same timings and seeds.

## What made the builder better

- **Power for a new piston is tried from up to 4 segments** (`POWERS` in `build/place.rs`). A ring of three did not always get to PL6 because the builder took the power that was cheapest *before* its glue was connected. PL6 with 4000 steps: 3 of 24 builds before, 9 of 24 after. Ten of these graphs: -0.087 +- 0.047; at 2.5 to 3.33 bps the same as before within the error (+0.06 +- 0.11; a second test +0.01 +- 0.07).
- **Unconnected parts are built alone and put side by side** (`build/parts.rs`): the same or lighter, much quicker (twelve pairs 450 s to 13 s, three snakes 172 s to 20 s).
- `shift` can move a whole unconnected part: -0.04 over 14 graphs, best for three snakes (one at PL3).
- A cycle that is a shorter one a few times over has a timing now: a pair with 2 moves in 12 ticks had none.
- The search for the cheapest power stops earlier: snake of 20, 57 s to 15 s, the same flyer.

**Tested, no gain:** a steeper price for heavy segments. All along (2 to 5 for 1.4 to 1.6): the ring of three gets PL6 in 19 of 24, but graphs at 2.5 to 3.33 bps are 0.35 +- 0.09 heavier. Only near the end: +0.01 +- 0.06 there. So the price is not why larger flyers do not reach the lowest PL. Also no gain: looking at several glue layouts at once (`insert_wide`, or 2 or 4 sets of glue around a new piston: -0.03 +- 0.12, +0.03 +- 0.08), keeping the cost of facing blocks.

## Does the way unconnected flyers are combined matter?

- They can share power, which saves blocks: a pair alone has 6, three pairs 17, six 32, twelve 66 (5.5 each).
- The lowest PL does not get lower. With exactly the same graph a ring of three with a pair is PL6, as the ring alone: the exact solver says that PL5 is impossible within 2 blocks of four different layouts, and within 3 blocks of the best one and of the ring alone. A star with 8 points stays at PL12 with 2 or 4 pairs beside it.
- When the parts move against each other hardly matters: three pairs 17 or 18 blocks, pair and ring 21 to 24.
- One segment can power everybody: then 23 of the 24 segments of twelve pairs have 2 blocks or fewer, and that one has 40. For a snake of 20: 17 of 20.

**A trap: many of these flyers do not have exactly the graph that was asked for.** Only three moments to move exist at one move per 6 ticks, so segments of different parts often move alike, and then a piston may be carried by one of either part, or two pistons hit the same segment at once. The pistons that were asked for are there, but read back (`graph-construct timing`) the parts can be connected.
[exact_same.py](exact_same.py) only counts flyers with the very same graph. All 30 "ring and pair at PL5" of the exact solver were such: chains of five. It has `--same` now, which forbids that.

## A power block as connecting glue (found by the exact solver)

Glue, observer, glue in a row along the way it flies is one segment for a stroke that hits the back piece: the glue takes the observer along, and that pushes the front glue. No piston may hit the front piece itself. [bridge.diff](bridge.diff) lets the builder do it:
a ring of three pulls is PL6 in 6 of 6 short builds (never below PL7 before; two of these flyers fly 80 of 80). 15 graphs at 2.5 to 3.33 bps: mostly the same, one small graph 9.0 to 7.0. Going on from the four PL14 records (40,000 steps, 5 seeds): no block less than without it. In the records only 1 of 596 blocks of glue can simply go ([bridges.py](bridges.py)).
In the shared code since the evening of 30 December (`Builder::bridges` in `build/glue.rs`, `Layout::pieces`). With it 15 graphs at 2.5 to 3.33 bps: -0.10, 13 of these graphs: -0.09, nearly all of it from two small ones. Of 56 short builds 10 use it (all of a ring of three pulls or one small graph at 2.5; none of the 24 at 3 and 3.33 bps), and all 10 fly 80 of 80. Such a flyer read back has a segment more, the front piece, that the other one shoves along; `Layout::bridged` puts them together again when the builder goes on from it.

## Is power the way to PL13 at 3.33 bps? (Ruben's idea)

- How the four PL14 records do it ([told.py](told.py), [told.diff](told.diff)): 360 pistons, 168 power blocks. 60 of these feed one piston, 53 two, 26 three, 29 four, none five.
- What the builder tries: power through stone is 20% of all tries and is hardly ever kept. Redstone that goes along with several segments in turn is only 0.1%. 59% of the tries have a power block for one piston.
- A move that plants a power block where several pistons could use it, and then puts them back around it ([plant.diff](plant.diff)): from nothing +0.10 +- 0.05 (15% of the turns) and +0.05 +- 0.05 (40%), from the records nothing.
- What if power weighed nothing ([free_power.py](free_power.py), 20,000 steps from the records, 2 seeds)? Without their power blocks two of the four get to 13 and two stay at 14, because of one segment that has 8 glue and no power at all.
- The same from nothing ([free_new.py](free_new.py), 8000 steps, 5 seeds): the level without power blocks, when they are free, is 1.45 to 2.2 below that of usual builds for the four graphs of the records, 1.6 at 3 bps and 1.7 to 2.0 at 2.5 bps. That is all that power costs, so PL13 would take more than half of it. The records have 41 to 44 power blocks, usual new builds of the same graphs 45 to 53: lighter flyers do have fewer.
- **Redstone that goes along with several segments in turn** ([often.diff](often.diff)), in about 30% of all turns: nothing. From the four records (25,000 steps, 4 seeds) still 7, 10, 10 and 10 too many at best. In a short run with half of the turns 70% of the tries were too heavy, 3% were kept, and none was in the best flyer.

## The segment that stays at 14 without any power (segment 0 of all four records)

It is only pulled, by four others, and pushes one of them three times. [root_alone.py](../whole_20261227/root_alone.py): can it be 13 if only it and its four partners change?

| record | partners of any weight | partners at most 14 | at most 16 |
| --- | --- | --- | --- |
| 21 segments | yes, within 1 block | no within 1 | no within 1 |
| 22 | not within 1, yes within 2 | no within 1 | not asked |
| 23 | not within 1, no answer within 2 in 10 minutes | no within 1 | not asked |
| 24 | yes, within 1 | no within 1 | no within 1 |

So close to these layouts it costs a partner of 17 or more. PL13 needs other layouts or graphs. Not a proof: nothing further than that was asked, and all other segments stayed as they are.
