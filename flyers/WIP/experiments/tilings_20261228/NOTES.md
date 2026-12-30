# Tilings: how light can a segment be when copies of it fill all of space? (28 December 2026)

One segment with its pistons goes into a box, and copies of that box fill all of 3D space. Copies may do the same some ticks later. Any copy may push, pull or power any other one. This is the lightest that any endless flyer of
equal segments can be: there is no back, no front and no side, only neighbours.

**The tool:** `graph-construct tile WORD --blocks N --pl N` ([tiles.rs](../../../../tools/src/construct/tiles.rs), [TOOLS.md](../../../../docs/TOOLS.md)). It does not try places at random as the solver scripts `any.py` and `two.py` in this folder did. At a low PL a segment has
only a few blocks of its own, so it takes all shapes, and for each of them all pistons that fit; each piston says where the copy that brings it has to stand, and those steps are the tiling. So "none" means that there is none.
Checked: the old rules of the builder, which know nothing about tilings, accept the middle segment of a finite piece and find the same load (a Rust test).

## The lowest PL per mixture

All copies turned the same way, mmww, mmmww, mmmmww. Every number is exact: one PL lower was tried with all shapes and there is nothing.

| pulls (the other moves are pushes) | 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- |
| N2 (2.5 bps) | 5 | **4** | 7 | | |
| N3 (3 bps) | 8 | **7** | 8 | 11 | |
| N4 (3.33 bps) | 10 | 10 | 10 | 12 or more | 13 or more |
| N5 (3.57 bps) | 14 or more | **13** | ? | ? | ? |

N5 is not finished: 13 was found with 6 blocks of its own; at 12 there is nothing with up to 6 for 0, 1 and 2 pulls; 0 pulls was asked at 13 with 5 only. N4 with 3 pulls: nothing at 12 with up to 6 (7 was cut off after 15 minutes), with 4 pulls nothing at 13 with 6 (`more.sh`).

![tiles](tiles.jpg)
A piece of the lightest tiling per speed: one segment, its neighbours and theirs. It goes on like that on all sides; the flyer goes to the right. The pieces are from `graph-construct tile .. -o`, the picture from [tools/picture.py](../../../../tools/picture.py). What one sees:
- **4, 7, 10, 13: every further move in a row costs 3 PL**, with one pull each time.

- **Mixing helps, only pulling is terrible.** One pull is the best or as good as the best everywhere. With only pulls it is 3 to 4 PL worse, because a sticky piston that has just pulled still touches the segment, which then carries it along
  for the rest of its moves. So the "holy grail", flyers of nothing but pulls, starts at PL7, 11 and 13 even without a back or a front.
- **Neighbours take 1 or 2 PL off.** The lightest endless *chain* (every copy one step further, nothing beside it) needs 6, 8 and 10 with pushes only ([chain_floor.py](../../../../tools/chain_floor.py)). At N2 it is 5 with neighbours: they power each other's pistons, so a segment needs less of its own.
- At N2 with one pull a segment is **one slime block and one redstone block**, plus two pistons: PL4.
- Turned and mirrored copies did not help where they were tried to the end (N2, N3 up to PL7), observers and lightning rods neither (N2).

## Less than all of space
`--wall` (no step leads straight ahead: a layer without end to the sides), `--tube --turns` (one chain, or up to eight around each other), `--ring --turns` (at most eight copies, a real flyer):

| | all of space | wall | tube | ring of up to 8 |
| --- | --- | --- | --- | --- |
| N2 | 4 | 5 | 5 | none up to 8 |
| N3 | 7 | 8 | 8 | none up to 11 (up to 6 blocks of its own) |
| N4 | 10 | 10 (with 1 pull) | 11 or more (with 2 pulls) | not asked |

So nearly all of the help from neighbours is already there in a single layer or a bundle.

## What a loop costs (`bend.sh`)
In a tiling the copy that pushes a segment stands behind it: 1 or 2 blocks back when it is where this one was 4 ticks before, which is 2 to 2.3 blocks back on the average. In a loop somebody has to push from further ahead, because it all comes round again: on the average
by nothing. `--pusher X` asks for tilings where the pusher is X blocks ahead (natural: -1; a loop without end: 1 at N2, 1.2 at N3, 1.33 at N4 on the average):

| lowest PL | -1 | 0 | 1 | 2 |
| --- | --- | --- | --- | --- |
| N2 | 4 | 7 | 7 | 8 |
| N3 | 7 | 9 | 10 | 11 or more |
| N4 | 10 | 12 with 2 pulls, 13 with 1 | 13 or more with 2 pulls, 14 or more with 1 | 14 or more |

At N4 these hold for up to 8 or 9 blocks of its own (12 and 13 were found, "or more" means none with so many). N3 with 2 pulls: 11 or more everywhere.

**A segment that is part of a loop weighs 2 or 3 more than one in a chain.** That is why the loop of a flyer is always the heavy part, however long the chains are, and why N4 flyers with a push loop never came below PL14. A flyer needs either such a loop, or a root that is only pulled (and then
the pullers have to reach back). It also says where a loop is cheapest: spread out over many segments it costs 3 for each, so it seems better to let few segments reach far that carry little else.

## Other start times at 3.33 bps
mmwmmw has nothing at PL10 with up to 6 blocks of its own, and at PL11 and mmmwmw at PL10 the search was cut off after two minutes. mmmmww has PL10 there. So moves in a row are the lightest, as far as looked.

## Open: several different segments in one box (asked by the user, 12:39)
All floors above are for *equal* segments. With several per box the mixture can be anything in between, and segments can share jobs, so it may well go lower. `tile` cannot do it: it would have to go through all pairs of shapes.
Proposal, not agreed yet: a step (to the side, ahead, in time) as one more kind of symmetry in the normal builder ([symmetry.rs](../../../../tools/src/construct/build/symmetry.rs)), which has turns, mirrors and shifts in time already. The steps themselves are part of the search. It gives no proofs, only light tilings; the test is whether it finds 4, 7, 10 and 13 again with one segment.

## mmwmmw, 30 December

At PL16 there is no tiling with 4 blocks of its own (complete). With 5 blocks: no answer in 45 minutes.
