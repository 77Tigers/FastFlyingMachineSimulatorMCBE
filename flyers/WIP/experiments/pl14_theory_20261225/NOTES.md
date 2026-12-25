# What every flyer at 3.33 bps has to pay (theory for PL14, 2026-12-25)

Branch `lab-theory`. Question: why do segments need so many blocks that only connect, and what must a PL14 flyer look like? Work in progress. **State: no PL14, no proof that rules out a kind of graph; a budget that says where the one block too many is.**

## Correction (02:20): the "PL14 core" was a mistake of the model, there is no PL14 yet

At 02:00 these notes said that the core of `loop_of_3_two_at_15` (segments 3, 4, 5) can be at 13 14 14 without the front, and at 02:05 all eleven segments were at 14 or less (`states/WRONG_RULE_*.json`). **Those layouts do not fly.** `finish.py`, which gives them to
`exact_layout.py`, finds them impossible: the first `core.py` let a piston push a redstone block or observer that only has glue beside or behind it, and such a block does not take the segment along. In 8 places a piston did that. It also did not look
at power at a wrong time. So `states/WRONG_RULE_*.json` are only good as a picture of what the wrong rule would save.

With the right rule for contacts (`core.py` now has it; `--loose` leaves out only power at a wrong time), the same core without the front stays at 15 14 15:

- 0 lanes of room around it: pair 4+5 no better than 15 14 15 (solver finished), with and without the power rule; pair 3+4 the same with the power rule (finished), segment 3 alone too. Pair 3+5: open (20 s each, no better one found).
- 1 lane of room: open (47 s, no answer).
- All three at once: not asked with the right rule.

"Finished" is within its limits: same pistons at the same x with the same timing, the lanes of the core as it is now, 1 plane more along x, the third segment fixed, blocks of the front gone, no power through glue of another segment. A solid block passing a
push on to the block in front of it is left out as well (the first block behind the contact glue is allowed).
So it is **open** whether the front or the core costs the one block. The earlier `near.py` answers (one or two segments "possible at PL14") have the same mistake and count for nothing until asked again.

## Power is what costs the core its last block (02:35, `core.py` with the right contact rule, front gone, `--loose`)

Core 3 4 5 of `loop_of_3_two_at_15`, all three free, no room outside its own lanes, one run of about 30 s each. "No better found" is not a proof.

| Left out or changed | Best loads (3 4 5) |
| --- | --- |
| nothing | 15 14 15, no better found; also not with 1 step more along x, nor pairs with 1 lane of room |
| glue of two segments does not stick (`--off stick`) | 15 14 15, no better found |
| blocks may be in each other's way (`--off push`) | 15 14 13 |
| **no piston needs power (`--off power`)** | **14 11 14** |
| the pushers of 3 get power from outside the core (`--helped 3`) | 14 14 15 |
| the pushers of 4 (`--helped 4`) | 15 12 15 |

So the front is not in the way (nothing gets better when it is gone), it could **help**: a front segment with load to spare that powers the pushers of the two heavy ones. That is a new lead, not a flyer. Not checked: whether any front segment
can be there with power at the right moments and not at the wrong ones. The ring core of `loop_of_6_two_at_15` without its front shows the same: 15 15 stays (sets of up to three free).

Helped only for the pushers of 5: 15 14 13, 42 in all, but the spare block sits in 5 and the one too many in 3. Helped for 3 and 5: 14 14 13.

## Who can power whom, exactly (`whofeeds.py`, 03:20)

Right when it fires and never at a wrong moment, over the whole cycle, all kinds of source (redstone, rod, observer through its own glue or right into the piston), all phases of the three words:

- **The three pushers of a mmmmww segment that take turns as one column can only be powered by a segment of the same phase (redstone or rod), or one that runs 2 ticks earlier in the cycle's naming (A5 for A0; observers)**, mmmmww or mmmwmw. So: by the
  victim itself, or by a *twin*. What stood here before (the busy one could power the pushers of 5) was wrong: it has power at a wrong moment.
- If the pushers are split (one alone, two that take turns), each part has more sources, among them mmwmmw ones.
- A pull is powered by many: for one of phase A0 redstone of A2, K2, K4, G2 or observers of A1, K1, K3, G1. The segment that pulls it is not among them.

Which segments that leaves for the cores: the twin of S (the one pushed by the busy one X and reaching back) is the first front segment, pushed by the same X at the same planes. It is near, and **it already does it**: in both `loop_of_3_two_at_15`
and `loop_of_6_two_at_15` its redstone powers one of the three pushers of S (`powermap.py`), S pays one observer for the other two. The twin of the back B is the second front segment, 5 planes further forward: too far to help.
Third segments power 6 to 14 pistons in each PL15 flyer already, so help from outside is not new to the builder.

## The help asked exactly in `loop_of_6_two_at_15` (tools/exact_layout.py, all rules, PL14, new option `--part`: only the free ones have to be light)

Segments: X 0, B 1, S 4 (15), first front 2, second front 3, S pushes 9. **Proven impossible** with everything else as it is:

| Free | Room for blocks, pistons | |
| --- | --- | --- |
| 2 4 | 1, 2 and 2, 3 | impossible |
| 0 2 4 | 1, 2 (also with terracotta and power through others' glue) and 2, 3 | impossible |
| 0 2 3 4; 0 2 4 9 | 1, 2 | impossible |
| 0 1 2 4 | 1, 2, with terracotta and power through others' glue | impossible |
| 0 1 2 3 4 9 | 1, 2 | open (95 s) |

`loop_of_3_two_at_15`, 3 4 5 free, room 1, 2: open (45 s).

## One root for two laps (`oneroot.py`)

The loop of six with one chain, the pulls of the second lap from any segment with the right timing or a fourth push. On paper 2 blocks to spare; built (300,000 steps) 9 to 11 too many, the loop weighs 88 to 90 where 84 are allowed and the usual one has 86.
The second lap's light X (13 to 15) does not take over any reach. No gain so far.

## Where it stands (08:55): two cores without a front at PL14 exist, right rules; none with a front

"Right rules" = contacts, one piece, power at the right and never at a wrong time, all clashes, who carries is free (`--freed`). Still only the solver of `core.py`: blocks of the other segments are gone, their pistons may be in any lane.

1. **`loop_of_6_backs_at_15`, one lap (segments 1 2 3): 14 14 14** (`states/backs15_core_1_2_3_right_rules.json`). The front does not fit onto this one: the first front segment (0) comes to **18, 4 too many**, and that is the best for this core
   (solver finished, 2 lanes of room). The second lap (its image by half a turn) does not close onto it either: 4 fits with 12, then 8 comes to 18 and 9 does not fit at all.
   The question for both laps and both first front segments at once, with symmetry and all rules (`cases.py`, 0 1 2 3 free, 1 lane of room, 2 for pistons): 522 parts impossible, about 100 open.
2. **The loop of four of lab-graphs** (`from_lab_graphs/nine_segments_one_at_17.flyer`: X 1, arm B 2, the two that push B: S 0 and T 3). On paper only one split of the 7 planes works: **X 0, S and T 3 each, B 4** (S and T have to reach alike, else B still
   reaches for both). Alone (blocks above what the solver found, limits 1 lane): B at 4 planes 14; T at 3 14; S at 2 14, at 3 15 with its four pushes; X at 1 plane 17, so X stays flat. X and B together: **14 and 13** with B at 4 planes
   (`states/loop4_X_B_e4.json`). Then neither S nor T fits with that X and B: impossible at 14 and also at 16 (2 lanes of room), so each is at least **3 over**. In `nine_segments_light_loop` with its X as it is, T at 3 planes is impossible too (1 lane). The other 17 of B does not move by one plane either: S, T and B free, no room, impossible at 14 14 16.
3. Loop of three (`loop_of_3_two_at_15`) with B at 3 and S at 4 planes, X as it is: X 14, S 14 found; against 24 different such S no B fitted (each impossible in 1 s). B at 4 planes against X as it is: impossible (2 s, 2 lanes of room).
   Same with B and S free together and X as it is, B 3 and S 4 planes, 1 lane of room (`split.py`): 183 parts impossible, 39 open.

New tools: `assemble.py` puts segments together one by one, each light enough, with other draws each time. `split.py` asks a whole core in parts, by the lanes of the pistons, so that "none" is a proof (for all possible fronts).

## Proven floor for one segment of a push loop that carries like the known ones (`floor.py`, 04:05)

One mmmmww segment, pushed in slots 1 to 3 by the next one of the loop, pulled in slot 4, that brings the three pushers of the one before it. **Nothing else is there**, no other block of any segment. The solver says for its load (blocks + pistons that ride):

| reach e | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| floor | at most 10 | **14** (13 impossible) | **14** (13 impossible) | **15** (14 impossible) | **15** (14 impossible) |

Around a loop of three the reaches add up to 7, and the busy segment is flat (0), so the other two would need 7 with at most 3 each. That is the missing block, and within these conditions it is a matter of one segment alone: no other front can change it.
Each "impossible" took the solver 1 to 2 s. **What the proof covers:** its three pushers take turns as one column and stand in one plane, so do the three that it brings; it powers its own pushers itself; lanes up to 3 steps from its first pusher; 1 plane more
than needed at both ends. And who carries what, as in the known flyer: what the segment brings rides with the next one whenever that
moves too (so this one must not touch it then), and its own pushers ride with the one that brings them. **Without that last condition the solver has no answer yet** (`floor2.py`, 50 s), so this is a floor for this way of carrying, not for all. Not covered yet: pushers split into 1 + 2 or in two planes (the known flyers with e = 3.3 and 3.7 at load 14 do that), power from a twin, slot 2 pulled, terracotta, power through others' glue.

## Reach against load in the known flyers (`reaches.py`, 03:55): the clearest picture of the missing block

e = how far a segment of the push loop reaches back, from the blocks where it is pushed to the glue with which it brings the pushers of the next one (x at even speed). Around three segments the e's add up to 7, always. In all PL15 flyers the busy one X
is flat (e = 0, or -0.3), and the other two share the 7:

| | e at load 14 | e at load 15 |
| --- | --- | --- |
| B (pushes X, powers the pull of X) | 2.3 | 2.0, 3.3, 4.0 |
| S (pushed by X, pushes B) | 3.3, 3.7 | 4.7, 5.0 (and 3.7 in one) |

2.3 + 3.7 = 6, so **one plane of reach is missing**. (Seen in the bank, not a proven floor. The load hardly depends on e: 11 or 12 blocks for everything from 2 to 5.) So a PL14 flyer needs one of:

1. an X that reaches one plane itself. Its floor alone, without the others (`hub_floor.py`), is 12, so nothing forbids it yet;
2. laps that share: a lap whose X has no front to push (`oneroot.py`) can take 2 planes, then 0 + 2.3 + 3.7 and 2 + 2.3 + 3.7 make the 14 of two laps. The builder does not find that by itself (the light X took 0 to 1.7 so far);
3. a loop with less reach per segment: 3 x pushes - 2 x laps, so partners that run more than 4 ticks later.

`hub_floor.py` also says what one segment can do at most (alone in 5 x 5 lanes, reach 0, own pushers powered by itself, a true lower bound for these pistons at these places): 6 pushes and a pull for others 12, 8 or 9 pushes 14, 9 pushes and a pull 15.

## Next (for whoever goes on)

1. `python core.py FLYER 3,4,5 --near 1 --loose --seconds 90 --time 40 --state out/l3.json`, then all three free (`--size 3`). FLYER is `flyers/bank/pl15/loop_of_3_two_at_15.flyer`. 0 too many: `grow.py` puts the front back
   (order 2, 0, 1, 6, 7, 9, 10, 8), `core.py` with all segments repairs what is too heavy, `finish.py` makes the flyer; only the simulator (80 cases) then says that it flies.
2. The same for the cores of `loop_of_6_two_at_15` and `loop_of_6_backs_at_15`.
3. Fix `near.py` and `view.py` in the same way: contact = glue, or a solid block with glue in front of it. In `view.py` the mistake only makes the bound lower, so its bounds stay true, but weaker than they could be.
4. The graph with one root for two laps (see the budget): on paper 41 per lap where 42 are allowed, if the blocks per lap stay at 30. `few_chains.py` built such ones before, at 46.5 per lap or more in short builds.
5. The bound for a graph (free places along x) is not started, nor the check against the 7000 built graphs.

## The budget of the back (`budget.py`, `ride.py`)

All PL15 flyers have a loop of three pushes per lap: a busy one X that also pushes the front (7 blocks + 7 pistons) and two that reach back. PL14 allows 42 per lap, all of them have 43 or more:

- 29 blocks + 14 pistons (`loop_of_6_two_at_15`, `loop_of_3_two_at_15`: 30 + 14) or 30 + 13 (`loop_of_6_backs_at_15`). 29 + 13 would be PL14. (Counted in the bank, not a proven floor.)
- The 14th piston: the bar with which segment 4 reaches back lies beside two of the lanes from which it is pushed. The piston of slot 2 is then beside the bar in slot 4 as well, and rides with it for nothing. **Rule: the bar may lie beside
  only the lane of the piston of slot 3**, else a rider more; going around costs a block more. That is the 1 too many.
- X can not get lighter: its two bundles of 3 pushes, a pull and its own pistons make 7 at two of its moves.

## Who can push whom (`words.py`, one piston at a time, all 105 words, also odd ticks)

Only three kinds of segment can get all four moves as pushes of one other: mmmmww (from a mmmmww 4 ticks later, or 5 other words), mmmwmw (from mmwmmw) and mmwmmw (from mmwmmw). mmmmww among themselves (`partners.py`): a push always comes
from 4 ticks later; a pull of slot k from 2k ticks later, nothing else. Two segments that are images of each other are 0 or 6 ticks apart (0, 3, 6, 9 with odd ticks), as x has to shift by a whole number. So no mmmmww flyer has segments that are all alike.

## Loops without a front (`rings.py`)

Pushes only: 16.3 to 16.7 per segment for 3, 6, 9 and 12 segments, so the length makes no difference. With slot 4 pulled by the loop itself: heavier (19 to 20 at 10,000 steps).

## The idea

Take a flyer and look at only one segment (or two), with only the pistons that move it or that it carries. Keep everything along x and in time, but let all lanes (y, z) be free. The fewest blocks that still work are a
**lower bound** for that segment with those places along x: a real flyer has more things in the way, never fewer. `view.py FLYER SEGMENTS` asks the solver for it. `--power`: it also has to power the pistons that it powers in the flyer.
Limits of the bound: a box of 5 x 5 lanes, the same places along x and the same pistons as in the flyer; blocks at most 1 plane outside the needed ones (`--margin`).

## Seen so far: `six_segments_three_at_14`

Blocks (glue, redstone, observers, rods), without pistons. "Open" = the solver ran out of its 20 s, so the number is only what it found or proved until then.

| Segment | Real | Alone, no power | Alone, with its own power |
| --- | --- | --- | --- |
| 0 | 8 | 3 | 5 |
| 1 | 10 | 4 to 8 (open) | 4 to 8 (open) |
| 2 | 10 | 8 | 8 or more (the 8 without power is proven) |
| 3 | 9 | 4 | 6 |
| 4 | 9 | 3 | 5 |
| 5 | 12 | 6 | not finished |

First reading (one flyer only, not a rule yet): segment 2 has 2 blocks above its floor, the others 3 or more. What is above the floor comes from the others being in the way, from power, or from slack; `view.py` with two segments at once should say which.

## Proven / failed

- Proven: only the finished numbers of the table, within the limits above. Nothing about PL14 yet.
- Failed: the PL14 core, see the correction. One segment with 9 pistons is slow (no answer in 20 s).
