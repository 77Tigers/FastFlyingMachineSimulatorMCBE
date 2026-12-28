# Five directions (2026-12-24, 14:13 to midnight)

**Goal (user):** split the time about evenly over the five directions, more for the promising ones. Think a lot per minute. (Its branch is merged and deleted.)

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
- "Didn't work" means "not with this method". Only call something impossible with a proof, and say what the proof covers (user, 19:28).
- When stuck: which fact is the tool missing, which assumption might be wrong? Then change the method, not just the seeds or the time.
- A next step that has a name gets done, not suggested.
- Every lead stays in the list of open leads until there is a proof, a result or a clear reason.
- After every few failed tries one idea that seems silly.

## Open leads

| Lead | Where it stands |
| --- | --- |
| **The new core** `six_segments_three_at_14` (A0 A4 A2 A2 A4 K2), PL15, 3 too many in all | its three heavy ones cannot reach 14 with the others as they are (proof, 2 blocks of room), nor with one other changed along (proof, 1 block). Open: two or three others changed along (`cases.py` logs: hundreds of parts left), and other graphs near it |
| Climb (`climb.py`) from other families, longer, with 7 to 9 segments | 7 segments: falls back to 6; the scoring for larger graphs is not good yet |
| Two copies of the new core half a cycle apart | 12 segments, 6 too many, nine at 14 (`offset_copies.py`, `ocN/F_1_33` seed 22) |
| Two engines half a cycle apart whose chains end at one mmwmmw segment (user) | PL16 at 400,000 steps; the shared one weighs 9 to 15 and does nothing for the engines yet: they want pulls in their last move, a mmwmmw one can only pull in the first two |
| Hubs: a segment that does many jobs in 2 or 3 loops (user) | about 30 designs on branch `lab-hubs`: PL16 at best. Three segments pushed three times each are 9 to 10 pistons at once. **Two pushes per segment** (user, 03:19; `designs.py`, 30,000 steps, 3 seeds): two hubs that share their pushes are heavier the more they share. Above 14 in all: one normal loop 6 to 7 (so 13 for two), only the front shared 2 + 2: 26 to 32, all of it shared: 30 to 43, two fronts shared: 50 to 52. Every segment then has two partners in place of one |
| **A hub that gives power** to the pistons of its neighbours (user and lab agents, 03:20) | not tried yet: waits for what `lab-theory` finds about power from the front |
| **`nine_segments_two_at_15`** (climbed from `loop_of_3_two_at_15`, 11 segments before): 14 12 14 15 14 15 13 13 11, **2 too many** | the pair at 15 (segments 2 and 3): impossible with 1 block of room (proof); with 2 blocks 525 parts impossible, 952 open: go on with `cases.py flyers/bank/pl15/nine_segments_two_at_15.flyer 2,3 --free 2,3 --near 2 --shift 2 --pl 14 --time 25 --log flyers/WIP/experiments/five_directions_20261224/logs/nine_segments_2_3_near2.log` |
| A plain mmmmww core of six from the climb: 15 14 16 14 15 13, 4 too many | a chain in front: 6 too many over 9 segments at 60,000 steps; not climbed for long |
| The back and its pusher of `loop_of_12_quarter_turns` | 1302 parts impossible, 62 open (2 blocks of room) |
| Prices for graphs (`learn.py`) | guesses graphs that it did not see with correlation 0.8; adds up single steps only, so it misses what goes together well. A model that sees pairs of steps is the next thing |
| Pistons that go along by chance, shoving, odd ticks in `paper.py` | left out so far: only 981 of 6458 sets of six timings are possible without them |
| A light back (PL13) that is only pulled, by light ones | first builds: back 14 to 15, pullers 14 to 16, rest 19 to 21, and the back is not behind the others yet |
| Half mv4 (`0112`) that pulls a mmwmmw all four times | only the pistons were looked at |
| The law of reaching back for mmwmmw, mmmwmw and mv4 | `paper.py` has it in numbers for even ticks, not written as a rule |
| PL9 at 3 bps: the same tools (paper, learn, many, climb, cases) for 10 ticks | not started |
| PL3 with redstone only, with a reliable speed | needs a piston that two segments can carry |

## Table

| Direction | Question | Status |
| --- | --- | --- |
| 1 | What does one segment cost at least, by what it has to do? | done: chain 2.5 per move, loop 3m + 4 |
| 5 | The smallest flyer per speed: what is in the bank, then `small.py` for every speed | todo |
| 3 | Which flyers have fewer pistons than 2v / (5 - v), and what does it cost them? | done: it saves blocks, not push limit |
| 4 | Cut and join the best flyers from 3.75 to 4.4 bps | open: PL36 at 4.17, PL44 at 4.29 |
| 2 | Every small back with its price, only the light ones built | todo |
| 1, 4 | Pistons that fire twice per cycle in the builder, for the speeds in between | paused: works, no record, see 5 |
| 2 | **Q1. How light can the very back be, if everything else is free?** Per number of pulls, 0 to 4 | done: see 6 |
| 2 | Q2. Which rule stops the core of three at 43? One rule off at a time | done: being in one piece |
| 2 | Q4. Which graphs reach 14 on paper? A true minimum per segment, loops up to 6 | open: paper alone says nearly nothing, see 6 |
| 2 | Q3. How far does help from the front travel: only to neighbours? | todo |
| 2 | Q5. Does symmetry cost anything? | done for the bank: not at 3.33 bps, see 6 |
| 2 | **Q6 (user, 17:20). A back that is pulled 3 or 4 times** and pushes one or two others, 4 pushes in all at most | done: 72 per five, 70 needed |
| 2 | **Q7. Can the back and its pusher together lose one connecting block?** Only those two redone, with 2 blocks of room, for every PL15 flyer | open: impossible for most pairs, see the open leads |
| 2 | **Goal (user, 19:25): one segment at PL13 that is only pulled, only by segments at PL13, behind everything else. All others may be PL18.** Never give up on a lead: the next idea is tried at once | open |
| 2 | Q8. One loop with both kinds of back | todo |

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

## 3. One piston that moves two segments

**PL >= m * (1 + blocks per piston)**, exactly. Every shot moves some segments, and the pistons and blocks of all of them count in it. Add up over a cycle: every segment is moved m times, so
the shots carry m * (all pistons + all blocks) together. There are as many shots as pistons, and none carries more than PL. Holds for all 245 flyers of the bank that were tried, many are exactly on it.

So a shot that moves two segments is no gain by itself: it carries both. It only helps if the flyer then has fewer blocks *per piston*, and with fewer pistons it has more. All the
smallest flyers do share shots, though: fewer pistons and fewer blocks in all. It belongs to direction 5, not to low PL.

What could help is a piston that fires **twice** per cycle: then there are more shots than pistons. There is only time for that in cycles with two rests of 4 ticks, see 5.

## 4. Longer builds

The builder with many more steps (1,200,000 in place of 100,000, 2 to 4 minutes): **4.17 bps PL36 (was 38), 4.29 bps PL44 (was 45)**, both banked. 3.89 and 4.0 bps stay where they were. Other price growth: no difference.
Polishing the old flyers with the solver (13 min each) makes segments lighter but not the heaviest.

## 5. Pistons that fire twice per cycle

A cycle of a short and a long round, like `mm ww m ww` (2.14 bps) or `mmm ww mm ww` (2.78), has time for two shots per piston. The builder, the import and the export now know roles
with several shots (`physics.rs: Shot`), and so do `exact_layout.py` and `tiny.py`. A cycle of 2m + 4 ticks has time for one only, so nothing changes there.

- It works: random phases with free arrows, 5 segments at 2.14 bps, 30 to 40 s: PL15 before, PL10 with it; the explorer made PL9 with 4 segments.
- **No record.** 2.14 bps PL9 (2.5 bps has PL6), 2.78 bps PL14 (3 bps has PL10). A ring in which each segment is pushed by the one 4 ticks later and pulled once by the one before (`rounds.py`):
  2.14 bps PL11, 2.78 bps PL14, but the same ring at 3 bps PL13. So the round trip is not lighter at the speeds in between. Chains hanging off the ring made it heavier in 30,000 steps.
- Not tried: 3.18 and 3.46 bps. Not known to the estimate of the page. `cargo test` was not run yet after the change. 2.73 bps (`eight_segments_30_11`) is worse in a build of 2000 steps (PL16, was PL13), as there is more to choose from.

## 6. PL14 at 3.33 bps: questions that make the search smaller

The core of three (busy segment, back, pusher of the back) weighs 43 in the PL15 flyers and may weigh 42. On paper it is 46 less the pulls that the front does for it: three pulls at slot 3 give 43, 42 takes a
fourth one, at slot 1, by a puller that reaches 3 blocks back. `core_hunt.py`, 17 graphs with random pulls: 46 at best in short builds (`0_6p_5_7p5p`: 15 15 16), more pulls made it heavier.

A good question is about something that every PL14 flyer has, or makes the problem easier on purpose: a "no" then rules out a whole family. The five are Q1 to Q5 in the table (user, 16:10: start with the very back).

### Q1. The very back (`backs.py`: all 3.33 bps flyers of the bank)

Blocks + pistons of the segment that reaches furthest back, by how many of its moves are pulls. The best of each:

| Pulls | Back | Those that move it | Flyer |
| --- | --- | --- | --- |
| 0 | 12+4 = 16 | 12+4 | `three_segments_333_pl17` |
| 1 | **12+3 = 15** in nearly all PL15 flyers | 8+7 (pulls), 11+3 (pushes) | `screw_12_segments_333_pl15` |
| 2 | 11+5 = 16 (mmwmmw) | 11+5, 11+5 | `six_segments_mmwmmw` |
| 3 | **none in the bank** | | |
| 4 | 7+9 = 16, only 7 blocks | 9+7, 9+6, 11+3, 11+2 | `five_segments_3p33` (5 segments, no front at all) |

- The back is not light in any of them, but for other reasons: pushed, it has too much glue; only pulled, it has few blocks and too many pistons (2, 5, 8, 9 of them in its four moves).
- `five_segments_3p33` alone weighs 74 for five, 4 more than 5 x 14. A loop of three pushes alone weighs 51, 9 too many, and a front brings it to 43, 1 too many. But a front does **not** help the five
  (`helped.py`: every place for a chain, 1 or 2 chains): PL16 to PL17 at 120,000 steps. Nor the mmwmmw loop: PL20 at 15,000.

### Q2. Which rule costs the blocks (`exact_layout.py --off RULE`)

`six_segments_333_pl15`, target PL14, every other rule kept. **Being in one piece is what costs.** Without it (`--off whole`) the solver finds PL14 at once, and even PL13; PL12 is impossible within 2 blocks
of the flyer. `carry` (pistons need no one to carry them) also gives PL14 at once, but that is most of the work. No answer in 25 to 50 s without `stick`, `blocks`, `power`, `quiet` or `near`; without
`pistons` still impossible, with the core of three free and 1 block of room.

Even the plain loop of three pushes (PL17) reaches PL13 when it may fall apart: connecting costs it 4 PL. In the PL15 flyers (`graph-construct parts`: needed glue, connecting glue, power, pistons):

| | needed | connecting | power | pistons | in all |
| --- | --- | --- | --- | --- | --- |
| back | 5 | **6** | 1 | 3 | 15 |
| its pusher | 5 | **4 to 5** | 2 | 3 | 14 to 15 |
| busy one | 5 | 0 | 2 | 7 | 14 |
| the front | 4 to 7 | 0 to 3 | 2 to 3 | 3 to 6 | 12 to 14 |

So needed glue is the same everywhere, and half of what the back and its pusher have only connects. **PL14 needs one connecting block less in those two.**
`exact_layout.py --pieces` says in how few pieces the segments can be at PL14, a measure of how far away a graph is. Often too slow to finish.

### Q4. Limits on paper

- *Pistons* (`riders_bound.py`): the solver spreads the pistons as evenly as the words allow, geometry left out. Close to real flyers (24 for 27, 46 for 48, 12 for 12), so the PL15 core (13 pistons) can hardly do better.
  The mmwmmw loop has 5 per segment where 4 would be possible.
- *Places along x* (`blocks_bound.py`): 21 to 28 blocks for graphs that have 47 to 60. Says nothing: distance along x is not what costs, going around other blocks sideways is.
- 448 random graphs of 4 and 5 segments (`cores.py`): the number of pistons does not predict the PL. The best was PL19 to PL22, with 15.5 blocks per segment; the good flyers have 9.4 to 10. All the difference is blocks.

### Q3. Does help from far away work? (first look)

`swap_moves.py` gives one move of a heavy segment to any other segment that can make it, and builds on from the flyer (8,000 to 10,000 steps, one seed): no change of `six_segments_333_pl15` (45) or
`loop_of_3_two_at_15` (49) is lighter. Two of the six-segment ones come out as heavy in all as it was (4 too many), with one segment at 16.

**A fourth pull does not pay** (`fourth_pull.py`: a loop of three pushes, one chain of 3, every way to share its pulls out). A segment carries in some move at least as many pistons as it makes pushes, so on paper
one that only pushes twice can have 12 blocks. All 160 graphs with 3 pulls and all 240 with 4 were tried (10,000 steps; 88 and 240 of them built in the time), the best at 100,000 steps, 3 seeds each:
the loop weighs 46 to 48 with 3 pulls (the known graph, each of the three pulled once in its last slot) and 49 to 52 with 4. The pull in the second slot costs more than it gives. So "46 less the pulls" is wrong past 3.

`swap_moves.py` on `five_segments_3p33`: 47 single changes and 379 pairs, none is lighter.

### A new way to search: light enough first, then in one piece

As being in one piece is what costs, `exact_layout.py --pieces --rounds N` turns it around: it starts with a layout that keeps the push limit and falls apart, and then frees 1 to `--size` segments at a time and
asks for fewer pieces, always within the push limit. The number of pieces too many says how far away it is. (A PL15 flyer with two segments at 15 is 2 away by itself: take one connecting block out of each. So only fewer than that is news.)

| Flyer | Target | Pieces too many, after 90 s |
| --- | --- | --- |
| `loop_of_3_two_at_15` | PL14 | 12, down to 2 |
| `six_segments_333_pl15` | PL14 | 5, down to 3 |
| `nineteen_segments_3bps` | **PL9 at 3 bps** | 35, down to 18 |

For the 3 bps flyer PL9 is proven impossible within 1 block of it in one piece (45 s), and possible in pieces.

**One chain for two laps does not pay either** (`few_chains.py`): a chain costs its segment 4 pistons, so a loop of 6 with one chain should have room for more blocks. In builds of 80,000 steps it weighs 46.5 to 50.5 per lap,
the loop of 3 with its chain 46 to 48.

### Q5. Symmetry

The best flyers of the bank per speed, and those 1 PL above: at 3.33, 3.57, 3.75 and 4 bps some of the best ones are their own image (2 or 4 turns), so it costs nothing there. At 3 bps the best symmetric one is PL11
and the best one PL10, and up to 2.73 bps none of the best is symmetric. So for PL14 it is safe to look at symmetric flyers first; for PL9 at 3 bps it is not.

### Q2, more: no three segments of the best symmetric flyer can fix it

`loop_of_12_quarter_turns` has only one kind of segment at 15 (the back). All 21 sets of that one and two others, redone with room 1 block around for glue and 2 for pistons, target PL14: **15 are proven impossible**. The 6 that
are open after 200 s all have the pusher of the back in them (segment 0). So if PL14 is near there, the back and its pusher have to change together.

### Q6. A back that is pulled 3 or 4 times (user, 17:20)

On paper: the sticky piston of a pull is right in front of the back afterwards and rides along for the rest of its moves. So in its last move the back has 3 of those (with 4 pulls), and one piston for every push that it
makes. With 7 blocks that leaves room for 4 pushes. `five_segments_3p33` makes 5, and has 7+9 = 16.

- `pulled_back.py`: back A0, pullers of slot 1 and 3 A2 and A4, any others, the builder picks the rest. The best of all graphs with 5 segments is **A0 K0 A2 K4 A4**, which is `five_segments_3p33` itself. With 6 segments: heavier in 6,000 steps.
- 3 pulls and 1 push (A0 A2 K4 A4 K2, and with K0): PL17 with 60,000 steps, the back 9+8. No better than 4 pulls. Banked as `back_pulled_three_times`, the first of its kind.
- Twins (`twins.py`: a heavy segment shares its work with a second one that moves the same): worse, PL17 to PL18 at 200,000 steps. More pullers around the same back get in each other's way.
- Random loops with such a back (`cores.py .. 3 4`): PL22 and more.
- **Two copies cut and joined** (`cut_join.py`, 104 of 185 cuts built): one cut is as light as the core itself. Segment 2 pulls 1 and pushes 4 of the *other* copy: PL16, 15 16 15 15 13 for each half, so only one kind of
  segment is at 16. Banked as `two_pulled_backs_joined`.
- 12 builds of that with 800,000 steps: PL16, the best halves weigh 74 (`14 16 15 14 15`), as much as the core alone, but now in most only the **back** is at 16: 7 glue, no power, 9 pistons, `2 5 8 9` in its four moves.
- Its own four pistons are spread evenly over its moves (2, 2, 2, 3). What piles up are the pistons for its 5 pushes, in its last two moves. Giving one of the 5 to another segment (`swap_moves.py`, both halves at once, 67 changes,
  the best four at 300,000 steps): the back gets to 15 or 16, but another one goes up. PL16.
- Pullers on odd ticks do not exist: no mmmmww, mmmwmw or mmwmmw segment an odd number of ticks away can pull a mmmmww back at all.
- On paper: these five have 47 blocks, and their pistons, spread as evenly as possible, add 24: 71, and PL14 needs 70. So PL14 needs a block less here **and** a perfect spread. PL15 (75) is possible on paper.
- **The other cut** (`cut_join.py .. 2 2`: only segment 0 pushes 2 of the *other* copy): PL16 with **72 per core**, `16 16 16 12 12` (600,000 steps, seed 2 of 12). The lightest five so far; two of them have 2 to spare.
  Single changes (116, 25,000 steps): no less than 73. Banked as `two_pulled_backs_72`.
  The two best of those changes at 600,000 steps, 6 seeds each: 73 to 81 per core, one or two kinds of segment at 16 (`16 15 15 14 15`, `14 16 15 14 15`). The solver, 3 times 150 s, moves nothing: the first three
  stay at 16. So the 2 to spare do not come over by single changes; two changes at once (665 pairs, 267 built, 12,000 steps): none is lighter either.

### Other timings (user, 18:00)

`who_can.py`: all 105 words of 4 moves in 12 ticks (10 kinds, by how the 4 ticks of rest are spread: `0004` is mmmmww, `0202` mmwmmw, `1111` mv4, the rest is in between), and who can make all four moves of whom alone.
Only two segments are looked at, so what takes a third one to carry the pistons is missing, and neither glue nor power are checked.

- **Pulled** all four times by one: only `0202`, by another `0202`, by `1111` (mv4) and by `0112` (half mv4). `0022` gets up to 3.
- **Pushed** all four times by one: `0004` by all kinds but mv4; `0202` by `0202`, `1111` and `0112`; `0022` by `0022`, `0121`, `0211`.
- So mmwmmw is the one that goes with both mmmmww and mv4, as the user says, and half mv4 (`0112`) can do the same for it as mv4.
- **mv4 that is only pulled is possible, with two other timings near it.** Among mv4 segments only it is not: whatever can power such a piston also powers it at a wrong moment while it waits. One mmwmmw segment solves that for
  the power, but then the power has no place beside the glue. Of 402 pairs of other words that gave a plan 45 allow all four pulls, like mmmmww with mmwmmw. 27 of them built. The best: three mv4 and two mmwmmw, PL31 to PL32 at 60,000 steps,
  banked as `mv4_only_pulled` (PL32). (Sticky pistons cannot take turns like pushers do: powered together they all fire together.)
- **mv4 with two mmwmmw segments: PL24 with 3 segments** (`mv4_and_two_mmwmmw`); three mv4 alone need PL33. Two mmmmww and one mmmwmw on odd ticks: PL21 (`two_mmmmww_and_mmmwmw_odd`). Both banked, found by `any_words.py`:
  4088 random loops of 3 to 5 segments with any words, all arrows allowed, 2000 steps, 82 built. Nothing below PL21, so odd ticks and half mv4 are no way to PL14 by themselves.
- **A helper with one job** (user, 18:25; `helper.py`): one more segment with any of the 105 words that takes over one move of a heavy segment. `loop_of_3_two_at_15`: 30 ways, only helpers with mmmmww and mmmwmw words can be moved by the
  rest at all; 5 too many at best after 5,000 steps (the flyer itself 2).

### Copies with an offset (user, 18:20; `offset_copies.py`)

Two copies, the second some ticks later, and one or two segments may be moved by the other copy too.

- `five_segments_3p33`: 6 too many per copy at best (10,000 steps), then PL16 with 400,000 steps, 73 to 78 per copy: no lighter than the cut without offset (72).
- `six_segments_333_pl15`, half a cycle apart, segment 3 may be helped: PL16 after 10,000 steps with `14 14 16 16 11 14` in both copies, 4 too many. 300,000 steps, 6 seeds: PL15 twice (15 in nearly all), the others PL16. The loop of
  three weighs 44 to 46 again. So these copies are one more PL15 flyer, not a step to PL14.

### Forward with pushes, back with pulls (user, 18:30)

A push moves what is in front and a pull what is behind, so a loop with a run of pushes and a run of pulls needs no segment that reaches far. Two questions: what does a link of an endless chain of pulls weigh, and what does the loop weigh?

- **mmmmww, each pulled once by each of the four in front of it** (2, 4, 6 and 8 ticks later): no such chain with PL20 in any of 36 ways to line it up (`chain_twice.py --by pull`, steps 0 to 3, room 4 x 4 x 6), and
  none with PL36 in the 2 ways that finished.
- **mmwmmw, each pulled (or pushed) four times by the next one**, 2 ticks later: with PL14 no endless chain of pushes (30 of 30 ways impossible) and none of pulls (27 of 30, 3 open). The endless chain of mmmmww pushes weighs 10.
- The loops themselves (`back_and_forth.py`: 3, 6 or 9 mmwmmw segments, any number of them pulled, the rest pushed): **PL21 to PL23** at 80,000 steps, about the same for every number of pulls. mmwmmw loops in which every segment gets
  2 pushes **and** 2 pulls are PL16. So pulls do help, but mixed within one segment, not one after the other: a segment with one kind of partner needs all four contacts on one side.

## 7. The law of reaching back (user's question, 20:20; `reach.py`)

Every push or pull is a step from the glue that brings the piston to the block that it moves. As x, with every segment counted as if it moved evenly, and glue beside the piston:

- a push by a segment that runs `lag` ticks later: **3 - lag / 6** forward (+2.33 for the normal push, 4 ticks later); glue right behind the piston: 1 more
- a pull: **-1 - lag / 6**, so back (-2.33 for the pull in the last slot, 8 ticks later)

Around a closed loop these steps have to be made up for by its segments, each by the distance between the blocks where it is moved and the glue with which it brings pistons. So for mmmmww:

> **What a loop has to reach back = 3 x pushes - pulls - 2 x laps** (a lap is 12 ticks of lag)

- Three pushes, one lap: 9 - 2 = **7**, always, also in longer loops: 7 per lap. The PL15 flyers spend 11 to 12 connecting blocks on it: 7 blocks of reach by two segments need 5 between, so **about half is sideways**.
- One push there and one pull back (8 ticks later): 3 - 1 - 2 = **0**. Nobody has to reach at all.
- Pulls only: negative, somebody has to reach *forward*.
- So the best loops have 3 x pushes = pulls + 2 x laps. This is sharper than "no loop of pushes only", and holds for every loop in the graph at once.

The solver obeys this law (it comes out of the pistons), but no tool used it to choose graphs until now.

**Splitting a question into parts** (`tools/cases.py`): the back and its pusher of `loop_of_12_quarter_turns` with 2 blocks of room, PL14: 1302 parts proven impossible, 62 not answered yet after 17 minutes (`logs/quarter_turns_1_0_near2.log`), after no answer
in 500 s as one question. All sets that were asked with the back but without its pusher are proven impossible.

## 8. Graphs written by the solver (20:30 to midnight)

1. **Weight on paper** (`paper.py check`): the solver places every piston along x and picks who carries it. The pistons per segment come out as in the real flyers, and the reach obeys the law of section 7. The best flyers are 2 to 3 blocks
   per segment heavier than on paper, random graphs 8 to 12. What makes the difference (`sideways.py`, 260 graphs): about 1.5 blocks per partner and 1.3 per pull.
2. **Learned prices** (`learn.py`): a price for every kind of move and partner, fitted to the graphs built so far. Correlation 0.78 to 0.84 with graphs that it did not see.
3. `paper.py find` lets the solver write the lightest graphs with those prices, for random timings or for **all** sets of timings: 224 of 1925 sets of five and 981 of 6458 sets of six can work (even ticks, nothing by chance).
4. `many.py` writes many different graphs for the best sets, `longer.py` builds the best for longer.
(`out/graphs_5000_steps.jsonl`, not in git: the graphs that the prices were learned from, except for those built with other steps.)
5. `climb.py` keeps the lightest flyers and changes one to three moves at a time.

| Core, nothing in front | Loads | Above 14 | How |
| --- | --- | --- | --- |
| loop of three pushes | 16 16 17 | 7 | known |
| `five_segments_3p33` | 16 16 15 14 13 | 5 | known |
| `six_segments_333_pl15` (with its chain) | 15 15 15 15 13 14 | 4 | known |
| `six_mixed_timings_by_solver` (mmmmww, mmmwmw and mmwmmw) | 12 16 16 14 14 17 | 7 | steps 3 to 4 |
| `six_with_one_mmmwmw_by_solver` | 16 14 14 16 16 16 | 8 | steps 3 to 4 |
| **`six_segments_three_at_14`** | **15 15 15 14 14 14** | **3** | climbed from the one above in 7 minutes, then polished |

What did not help the new core: a chain in front (PL17 and more at 30,000 steps), two copies joined (4 per copy at best) or half a cycle apart (3 per copy), a seventh segment.

**The solver got much faster**, which makes proofs possible: it is told how far a connected shape of n blocks can stretch (no answer in 180 s became a proof in 3 s), and `cases.py` splits what is left by where the pushers are. Three other
facts (one pusher per block, every block has a neighbour, every piston is carried by somebody) made no difference and are not in it.

**Large graphs**: the builder does get a bit worse with them. The same core with a longer chain in front weighs 47.0 with 3 more segments and 49.3 with 24 (20,000 steps), and 47.7 with as many steps per segment. So give large ones more steps.


## Later



## Does a third push cost a lot of glue? (2026-12-25, open)

Counted in 428 flyers at 3.33 bps, PL17 or lower, mostly of our own searches (702 mmmmww segments).
Glue + power blocks, pistons at the busiest moment, together:

| pushes one other segment | pulls | segments | blocks | pistons | together |
|---|---|---|---|---|---|
| 3 | 0 | 147 | 12.1 | 3.1 | 15.3 |
| 4 | 0 | 100 | 10.4 | 4.0 | 14.5 |
| 3 | 1 | 79 | 9.9 | 4.1 | 14.1 |
| 4 | 1 | 126 | 9.3 | 5.0 | 14.3 |

Only 3 segments push exactly twice, so this does NOT answer 3 against 2. And the flyers are chosen
for a low PL: a segment with more pistons has to have less glue to be in the list at all.
The one comparison we have (lab-hubs): a back with 2 pushes has one piston less, one or two blocks more.
A fair test: the same graph with a push taken away and given to another segment.

### The user's case: the front takes over one push (`loop_with_chains.py`, 03:45)

The user compared the 3 bps loop of five (3 pushes each) with the loop of five that has a chain in front of every segment, which pulls it once. In the bank: `pushing_only_3bps` 13 to 14 per segment
(10 to 11 blocks + 3 pistons); the loop of five in `human_3bps_original` 11 to 12, though it pushes a chain as well (7 to 8 blocks + 4 pistons); segments of `nineteen_segments_3bps` with 2 pushes and 1 pull: 7 + 3.

Same builder, 60,000 steps, 3 or 4 seeds, average load of a loop segment:

| Loop | bare loop | pushes a chain, no pull back | chain pulls it once | chain pulls it twice |
|---|---|---|---|---|
| 3 bps, five | 13.9 | 16.0 | **12.8** | 13.0 |
| 3.33 bps, three | 16.6 | 20.5 | **18.1** | 20.3 |
| 3.33 bps, six | 16.8 | 20.2 | **18.2** | 20.6 |

- The first pull takes 2 to 3 off every loop segment. The second one (second move, by the second segment of the chain) gives nothing at 3 bps and costs 2 at 3.33 bps.
- At 3 bps the pull more than pays for pushing a chain, at 3.33 bps it does not: that is the difference between PL10 and our PL15. So: get the pull without a chain per segment (one chain that pulls several).
- **Wrong in an earlier answer:** the law of reaching back counts segments that push, not moves pushed. A third push of the same segment does not change the reach.
- Not tried: a second pull in the first or third move, and other pullers for the second move.

### One chain that pulls the whole loop (`shared_chain.py`, user, 03:50)

A chain of three pushed by one loop segment; every loop segment is pulled once, in its last slot. Steps in proportion to the size (60,000 / 150,000 / 240,000), 4 seeds, middle value:

| Loop | each chain segment pulls | loop, per segment | chain, per segment | above 14, per lap |
|---|---|---|---|---|
| 3 | 1 | **16.2** | 16.2 | 11.5 |
| 6 | 2 | 17.0 | 17.5 | 13.8 |
| 9 | 3 | 17.6 | 18.0 | 14.5 |

- Same loop of 3: bare 16.6, a chain per segment that pulls it 18.1 to 18.3, **one chain for all 16.2**. So sharing the chain is right, up to one pull per chain segment.
- Longer loops with the same chain are heavier, also with 6 chain segments or with 2 to 4 loop segments that push the chain together (all with 60,000 steps only).
- **The user's torus** (`flyers/bank/pl23/torus_24_segments_333`, mmwmmw, 4 rings of 6): the rear ring pushes itself twice and is pulled twice by the next ring, which again is pulled twice by the third.
  So every segment has its own puller, and that one pulls it twice: the dear version of the idea on both counts. Rings 1 to 3 have 5 to 7 pistons and mostly 11 to 16 glue. Start over, do not repair.

### Helix or loop in front? (user, 04:00; `designs.py`, 3.33 bps, loop of 3 with 3 segments in front that pull it, 60,000 steps, 5 seeds, middle)

| In front | back, per segment | front, per segment |
|---|---|---|
| **helix** (chain that starts at one point of the back) | **16.0** | 16.0 |
| closed loop, pushed by the back at one point (2 + 2) | 17.7 | 18.3 |
| closed loop, every segment pushed by the back too (2 + 2) | 19.7 | 19.7 |
| nothing, bare loop | 16.7 | |
| nothing, neighbours in the loop pull each other | 17.7 | |

- They differ in one link: whether the front closes. By the law of reaching back every closed lap of pushes has to reach back 7; a helix has none in front, and all its pulls fit without reach.
- mmmmww segments can only push each other with 4 ticks between them, so a segment that starts k pushes further is 2.33 k blocks ahead. The pull of the last move (8 ticks) needs 2.33: fits. The pull of the second move
  (4 ticks later) needs 1.67, and the places are -2.33 and 4.67: 3 or 4 blocks off. **A second helix has the same places**, so it does not help either, unless it is hung on by another word or odd ticks.
- Helix segments that pull each other as well (3 pushes + 1 pull, both links), 250,000 steps, 4 seeds: 94.0 in all against 94.5, the best 8 above 14 against 10. Equal within the noise, but worth a place in the next climbs.
- **The estimate of the page** (`estimate_order.py`) counts pistons per moment, a row of glue per victim, shared power (2 pistons per block) and partners past 3. It is right within 1 block per segment for most of these graphs, but
  too light for chains that do not pull back (2.6 at 3 bps, 3.4 at 3.33), and for a second pull at 3.33 bps (1.9). It does not charge for pushes of one victim that come from several segments, unless there are more than 3 partners.

### A second pull that needs no reach (04:10 to 04:25; `second_pull.py`, `one_puller.py`, `two_strands.py`, `double_pull.py`)

On paper, all 105 words of 4 moves in 12 ticks:
- mmmmww pulled in its **third** move: a mmmwmw segment that starts 8 ticks later and is pushed three times by the same back segment stands exactly right (0.0 off). In the second move the best is 1 off, in the first 1 off.
- **One** front segment that pulls the back **twice** from the place where the back pushes it four times: only mmmwmw by mmmwmw and mmwmmw by mmwmmw, 2 ticks apart. Never mmmmww.

Built (100,000 steps, 3 or 4 seeds, best; in all / above 14):

| Graph | Loads |
|---|---|
| helix that pulls once (the known core, 6 segments) | 93 / 10, back 49 |
| the same with one mmmwmw segment that gives a second pull, on R, Q or P | 119 / 21 to 136 / 24, back 53 at best |
| two or three such segments in a row | no timing: mmmwmw segments push each other 2 ticks apart, not 4 |
| mmwmmw loop of 3, neighbours push twice and pull twice, no front | **50 / 8** (PL17; longer builds: PL16) |
| the same loop with a helix that pulls twice | 111 / 27, PL20 |
| mmmwmw loop of 6, neighbours push twice and pull twice | 111 / 27, PL19 |

So reach was not the only cost: a second puller costs more than it gives, also where it fits, and a pull by a neighbour that is there anyway is what pays (mmwmmw: 16.7 per segment instead of 19.3).
Not tried: long builds of these, and a mmwmmw loop of 3 as the back of something else than its own helix.
