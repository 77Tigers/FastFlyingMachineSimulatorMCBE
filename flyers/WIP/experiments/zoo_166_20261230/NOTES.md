# Graphs at 1.66 bps, as different as possible

30 December 2026. Ruben's challenge: varied graphs (long chains, large forks, unconnected parts), and for each the fewest blocks in all segments together and, apart from that, the lowest PL. The point is a better builder.

[zoo.py](zoo.py) has the graphs, [run.py](run.py) builds them for each aim (the aims `total` and `light` need a test build with [light.diff](light.diff): TOTAL=1 fewest blocks, LIGHT=2 as many segments of at most 2 blocks as possible). [versus.py](versus.py) and [knobs.py](knobs.py) compare builders on the same timings and seeds.

## What made the builder better

- **Power for a new piston is tried from up to 4 segments** (`POWERS` in `build/place.rs`). A ring of three did not always get to PL6 because the builder took the power that was cheapest *before* its glue was connected. PL6 with 4000 steps: 3 of 24 builds before, 9 of 24 after. Ten of these graphs: -0.087 +- 0.047; at 2.5 to 3.33 bps the same as before within the error (+0.06 +- 0.11; a second test +0.01 +- 0.07).
- **Unconnected parts are built alone and put side by side** (`build/parts.rs`): the same or lighter, much quicker (twelve pairs 450 s to 13 s, three snakes 172 s to 20 s).
- `shift` can move a whole unconnected part: -0.04 over 14 graphs, best for three snakes (one at PL3).
- A cycle that is a shorter one a few times over has a timing now: a pair with 2 moves in 12 ticks had none.
- The search for the cheapest power stops earlier: snake of 20, 57 s to 15 s, the same flyer.

**Tested, no gain:** a steeper price for heavy segments. All along (2 to 5 for 1.4 to 1.6): the ring of three gets PL6 in 19 of 24, but graphs at 2.5 to 3.33 bps are 0.35 +- 0.09 heavier. Only near the end: +0.01 +- 0.06 there. So the price is not why larger flyers do not reach the lowest PL. Also no gain: looking at several glue layouts at once (`insert_wide`), keeping the cost of facing blocks.

## Does the way unconnected flyers are combined matter?

- They can share power, which saves blocks: a pair alone has 6, three pairs 17, six 32, twelve 66 (5.5 each).
- The lowest PL does not get lower. With exactly the same graph a ring of three with a pair is PL6, as the ring alone: the exact solver says that PL5 is impossible within 2 blocks of four different layouts, and within 3 blocks of the best one and of the ring alone. A star with 8 points stays at PL12 with 2 or 4 pairs beside it.
- When the parts move against each other hardly matters: three pairs 17 or 18 blocks, pair and ring 21 to 24.
- One segment can power everybody: then 23 of the 24 segments of twelve pairs have 2 blocks or fewer, and that one has 40. For a snake of 20: 17 of 20.

**A trap: many of these flyers do not have exactly the graph that was asked for.** Only three moments to move exist at one move per 6 ticks, so segments of different parts often move alike, and then a piston may be carried by one of either part, or two pistons hit the same segment at once. The pistons that were asked for are there, but read back (`graph-construct timing`) the parts can be connected.
[exact_same.py](exact_same.py) only counts flyers with the very same graph. All 30 "ring and pair at PL5" of the exact solver were such: chains of five. It has `--same` now, which forbids that.
