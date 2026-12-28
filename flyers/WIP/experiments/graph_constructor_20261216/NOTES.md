# Graph constructor (2026-12-16, branch graph-constructor)

Carry graph in, working flyer out, fully automatic. Plan and rules: [GRAPH_CONSTRUCTOR_PLAN.md](../../../../docs/GRAPH_CONSTRUCTOR_PLAN.md);
progress with times: [CHECKLIST.md](CHECKLIST.md).

## How it works
1. `viewer/graph/timing.js` gives the timing: when every segment moves, and how every piston can spend the cycle.
2. `tools/src/construct/physics.rs`: everything moves along x, so for two blocks only their lanes and the x offset matter. A table per
   pair says which offsets ever go wrong, for any order of updates.
3. `timing.rs`: per move the kinds of piston that can make it, with the glue that carries it, the block that it pushes and its power.
4. `build.rs`: puts pistons where they cost least, joins the glue by shortest paths, then keeps taking out 1-6 neighbouring pistons and
   putting them back. 8 builders side by side; after each of 4 rounds the worst half goes on from the best half. The random numbers have a
   fixed seed and steps are counted, so the same graph gives the same flyer.

The graph fixes how many moves every arrow makes; the builder picks which ones (since 06:46), and may change that on the way.

Half of the builders look for symmetric flyers first (`build/symmetry.rs`): a turn or mirror around the x axis together with a shift in
time takes every segment to another one. Only one piece is placed, the images are copied. A shift of T ticks needs T x moves to be a
multiple of the cycle, because the flyer advances by whole blocks: at 3.33 bps 3 ticks (quarter turn) or 6 (half turn), at 3.75 bps 8,
at 3 bps 10, at 2.5 bps 4; at 3.57 and 3.13 bps only plain mirrors are possible.

On the website (Build button, `viewer/graph/builder.js`) the same code runs as WebAssembly, the builders one after the other.

## What helped
- About 20x faster steps (cost maps kept, only near the two segments, shorter paths first).
- Taking out neighbouring pistons together instead of random ones: about 1 PL lighter everywhere.
- Rows of redstone between a piston and the glue it pushes: some timings cannot be built without.
- Materials: some pairs of segments must be of different materials. If such pairs form an odd loop, the graph needs a third one and
  cannot be built with these pistons. Every failure left on the symmetric graphs that were tried is of this kind, but one.
- Letting the builder pick which arrow makes which move. One of many timings of the same graph was no help: the graphs with a gap have
  exactly one.
- Sorting the candidate places by their cost with the blocks that ride along, and stopping when no other place can win.
- Symmetric flyers: 3.75 bps PL26 -> 25, `hexagon_skip_333` 27 -> 24-25. Not better everywhere, so half of the builders go without.
- No use: looking only at the nearest segments per piston, fewer candidate places.
- Settings (heat, number of candidates, noise) hardly matter.

## Free arrows
Given only the words (when every segment moves), the builder picks who moves what. With the words of the human 3 bps flyer this gave
PL11 (`bank/pl11/free_arrows_3bps`); with that flyer's own arrows it stays at PL12.

## Files
- `graphs.json`: bank graphs with 2-5 segments. `proposals.json`: proposed graphs.
- `built.jsonl`: graphs built by `graph_evolve.mjs` (`built_0410.jsonl`: by an older, weaker builder). `words.jsonl`: sets of words.
  These are short builds and were checked by the constructor only, not on the 80 cases.

## How light can it be
Best flyers per number of moves m in a cycle: 1.67 bps PL3, 2.5 PL6, 3 PL11, 3.33 PL15, 3.57 PL22, 3.75 PL24 (m = 1 to 6). 4m - 1 fits 1, 3 and
4 moves, and would give 3.57 bps at PL19 and 3.75 at PL23.

**Above 3 bps every segment needs at least 4 pistons of its own** (2026-12-16). A piston needs 4 ticks to fire and 2 per move, so between two
of its firings it makes at most (P - 4) / 2 moves in P ticks. It always has the same block in front of it (blocks never leave their lane and
cannot pass each other), so it always acts on the same segment, and between two firings that segment moves as far as the piston. With 3
pistons on a segment, one of them has at most 3 moves from firing to firing on average, so 10 ticks for 3 moves: 3 bps at most. The same way:
2 pistons 2.5 bps, 4 pistons 3.33, 5 pistons 3.57, 6 pistons 3.75. All pistons have to be carried all the time, so the average segment
carries that many. So cycles between 3 and 3.33 bps (13 ticks, or 22 with pistons that fire twice) save no pistons compared with 3.33.
Not covered: one push that moves two segments at once, and pistons that are moved by other pistons.

## Moves right after each other
A segment that makes all its moves back to back and then rests ("1010100000" for 3 moves in 10 ticks) is the lightest kind at every speed
from 3 bps on (2026-12-16). Built with every set of words that stays the same 2 ticks later, so with all phases of one or more patterns:

| speed | only back to back | best with another pattern |
|---|---|---|
| 3 | PL12, 10.4 blocks on average | PL13, 12.8 |
| 3.33 | PL16, 14.2 | PL17, 16.5 |
| 3.57 | PL22, 20.1 | PL26, 25.1 |
| 3.75 | PL27, 24.1 | PL30, 29.2 |

The best human flyers at 3 and 3.33 bps (`mixed_screw_pl15`) only have such words too. So the word search only needs to choose how many segments
start at each tick: `word_evolve.mjs --rows`. At 2.5 bps it is different: the PL6 flyer has four back to back words (one per phase) and four of
"10001000".

## PL6 at 2.5 bps
`bank/pl6/ring8_2p5`, 8 segments, 80/80. The word search always ended with a single segment at PL7. In the best of those flyers two groups of four
segments flew next to each other, the second one a tick later, and the first group only was PL6 because it used a power block of the second one.
Alone it was PL7. With the second group 2 ticks later instead of 1 they help each other both ways: a ring of eight segments where every neighbour
moves every neighbour, all PL6 or less.

## What a segment is made of
Averages over the segments of the lightest flyers (2026-12-16), m = moves per cycle:

| speed | m | pistons it carries | power | glue | total |
|---|---|---|---|---|---|
| 2.5 | 2 | 2.0 | 1.4 | 2.4 | 5.8 |
| 3 | 3 | 3.5 | 1.5 | 4.7 | 9.7 |
| 3.33 | 4 | 4.5 | 2.0 | 7.0 | 13.5 |
| 3.57 | 5 | 5.9 | 2.1 | 9.6 | 17.6 |
| 3.75 | 6 | 6.6 | 3.0 | 12.1 | 21.8 |

So per move one piston, half a power block and, after the first move, 2.4 glue: **total = 3.9 m - 1.9**. With perfectly balanced segments that is PL6, 10, 14,
18 and 22. PL12 above 3 bps (m = 4 at least) would need 5.5 glue per segment instead of 7, so another way to lay out the glue, not a better search.

## The wave
In the lightest flyers from 3 bps on almost every piston is one of two kinds:
- X pushes Y, and X starts its moves 4 ticks after Y (85 %, usually all but one of the pushes on Y come from one X);
- X pulls Y, and X starts 4 ticks before Y (one pull, on the move before last).

So Y is pushed by the segment that starts 4 ticks later and pulled by the one that starts 4 ticks earlier. The reason: at C = 2m + 4 a piston has to rest
4 ticks after it fires and then makes all its moves back to back, so it moves exactly like a segment that starts 4 ticks after the move it caused:
one block of glue carries it the whole way. Segments 4 ticks apart form a wave: 3 phases at 3.33 bps (0, 4, 8), 5 at 3 bps, 7 at 3.57, 4 at 3.75. With the same number
of segments at every phase: 6 segments at 3.33 bps give PL16 (`target/ws_4_12_2`, 1 s), 4 segments at 3.75 bps PL24.

Graphs that keep to this rule are not light by themselves, though: over 5000 graphs built earlier neither the estimate nor the number of arrows,
partners, moves off the wave, or same-material neighbours says much about the built PL (correlations below 0.3). Building is the only good test.

## Engine behind, chain in front
For words with all moves in a row (cycle C = 2m + 4, start tick s), the races leave only these pistons (2026-12-16, `viewer/graph/timing.js`):
- a push on Y: brought by a segment that starts at s + 4. After its last move the carrier must rest while Y starts, or it would shove the piston into Y.
- a pull that makes move k of Y (k = 0 .. m-1): brought by a segment that starts at s + 2k + 2. It must rest at the tick at which the piston fires.

That also says where the carrier is, on average over a cycle (v = m / C moves per tick): **a pusher's carrier is 1 + 4v blocks behind Y, a puller's
carrier 1 + (k+1)(1 - 2v) blocks ahead of it** (2.33 both ways at 3.33 bps, for the last move). What does not add up around a loop of arrows has to be
bridged with glue: for a loop of a pushes and b pulls that goes w times around the cycle, 3a - b - 2w blocks.
- X pushes Y and Y pulls X (its last move): 0 blocks. So a chain in which every segment is pushed by the one behind it and pulled once by the one ahead of
  it needs no bridge, and carries exactly m pistons per segment all the time.
- Everybody who is pushed has a pusher behind him, so following the pushers ends in one of two things:
  - **a loop of pushes** (an engine). It has 2 to 2.5 blocks of bridge per segment: 4 blocks for the 2 segments at 2.5 bps, 11 for 5 at 3 bps, 7 for 3 at 3.33,
    17 for 7 at 3.57, 10 for 4 at 3.75.
  - **a tail**: a segment that is only pulled, by m segments that start 2, 4, .. 2m ticks after it. At 3 bps the tail pushes a chain of four (starts 0, 6, 2, 8, 4) and three
    of those four pull it; that has 10 blocks of bridge, for 5 segments.
- Which one is lighter depends on the speed. Of the 40 lightest flyers at 2.5 bps and at 3 bps all have a tail and no loop of pushes (also PL6 at 2.5 and PL11 at 3).
  At 3.33, 3.57 and 3.75 bps all 40 have a loop and no tail: there the tail needs 4 to 6 pulls, and at 3.33 even two chains (`target/loops.py`).
- More tails do not help: two tails save a few blocks of bridge, but every pull needs a power block of its own (6 segments at 3 bps: PL13-14 with two tails, PL16 with three,
  PL13 with one).

The best flyer at 3.57 bps shows it: PL20 with weights 20, 19, 18, 17 for the loop at the back, and 13 to 15 for the seven segments of the chain in front of it. So
only the loop at the back matters for the PL ("the back is sacred"), and the chain only helps by taking over one pull from each.

## Larger flyers are lighter (2026-12-16, 20:30)
If only the back counts and the others may be up to 6 heavier, the tail of the 3 bps flyer with 13 segments goes from 11 to 9 (the others to 13-16). So the back is not
the floor of the PL: more segments in front can take over its work, and those in turn need others in front of them. Balanced sets (every start tick the same number of times) at 3 bps give PL13 with 5 segments, 12 with 10, 11 with 15, and with 20 segments all but one segment at 10 or less
(19 segments, 11 for the tail, 9.3 on average). They need longer builds: 1,000,000 steps instead of 30,000.

## 3.33 bps: why PL15 (2026-12-17)
Details per round in [GAPS.md](GAPS.md), rounds 7, 9 to 14, 20 and 21.
- **The average load is 4 + glue and power per segment.** At 3.33 bps every piston fires once per cycle and rides along with the 4 moves in between, so with 4 pistons per segment (the
  fewest possible) each block of glue or power counts once, and each piston once. The best flyers are at 12 on average ([19 segments](../../../bank/pl16/light_screw_19_segments_333.flyer), PL16), a chain segment can weigh 10.
- **Only the loop at the back is too heavy.** With all moves in a row (starts 0, 4, 8) three segments push each other in a circle, and together they must be 7 blocks longer than flat ones.
  With any of the 105 words: 3 or 4 segments need at least 7 blocks, 5 need 5, 6 or 7 need 3, 8 need 2. But uneven words need more power and glue per move and end 1.5 per segment heavier.
- **How light the loop can be was measured by building only a piece**: the moves that the rest would make are left out, and segments in front may help without being moved themselves. That
  takes a second instead of hours, and nearly all seeds agree:

  | piece | least weight |
  |---|---|
  | loop of three without its last pulls | 10 + 11 + 17 = 38 |
  | the same, carrying the pushers for the first chain segment, nothing above 14 | 3 too heavy |
  | helpers in front that lend power and pulls | fits in 14 |
  | helpers that may only pull, 6 complete segments | 2 too heavy |
  | complete flyers, 7 to 12 segments | 3 too heavy: 16 + 15 + 14 |

  A helper that lends power needs only two blocks as long as nobody has to push it, so that help is gone in a complete flyer. Hence PL15 for these words.
- A loop with uneven words that gets one move each from the front needs 4 blocks of extra length instead of 7 (100000101010, 101010100000, 001010001010), but its pullers start at ticks that
  a usual chain does not have. All tails of 3 to 5 segments behind a usual chain were built: none better.
- **How the light flyers were found:** a long search from scratch stops at 13.3 blocks per segment, after 100,000 steps or 1,000,000. Starting with the loop and adding one segment at a time in front,
  with few bad steps allowed, gets to 12.1 with 12 segments in 13 s (`tools/word_grow.mjs`). With a given graph of 12 to 19 segments the builder gets PL20 to 23 in its usual 2 s, PL16 or 17 in half a minute.
- At PL15: 12 segments ([screw_12](../../../bank/pl15/screw_12_segments_333_pl15.flyer)); before that 20.

## Fewest segments (2026-12-17)
Every set of words was built once (`word_evolve.mjs --every`), the best ones more often. All are in the bank (80/80):

| bps | segments | PL | loads | blocks | in the bank before |
|---|---|---|---|---|---|
| 2.5 | [3](../../../bank/pl7/three_segments_2p5.flyer) | 7 | 7, 7, 6 | 20 | PL7 with 30 blocks |
| 2.5 | [4](../../../bank/pl7/four_segments_2p5.flyer) | 7 | 7, 6, 6, 4 | 25 | |
| 3 | [2](../../../bank/pl15/two_segments_3bps.flyer) | 15 | 15, 14 | 28 | 2 segments PL33, 60 blocks (the fewest at 3 bps) |
| 3 | [3](../../../bank/pl14/three_segments_3bps.flyer) | 14 | 14, 13, 13 | 38 | |
| 3 | [3](../../../bank/pl13/three_segments_3bps.flyer) | 13 | 13, 13, 13 | 40 | |
| 3 | [4](../../../bank/pl13/four_segments_3bps.flyer) | 13 | 13, 12, 12, 12 (69 builds of this set, none lighter) | 49 | |
| 3 | [5](../../../bank/pl12/five_segments_3bps.flyer) | 12 | 12, 12, 11, 11, 10 | 54 | 5 segments PL18; PL12 with 13 segments, 148 blocks |
| 3 | [5](../../../bank/pl12/five_segment_ring_3bps.flyer) | 12 | 12 five times | 59 | the only set of 5 where all move three times in a row |
| 3 | [19](../../../bank/pl11/nineteen_segments_3bps.flyer) | 11 | 11 once, 10 nine times, 8 or 9 | 181 | nearly PL10 |
| 3.33 | [2](../../../bank/pl21/two_segments_3p33.flyer) | 21 | 21, 21 | 40 | fewest blocks 64 (PL22) |
| 3.33 | [3](../../../bank/pl17/three_segments_3p33.flyer) | 17 | 17, 17, 17 | 50 | |
| 3.33 | [5](../../../bank/pl16/five_segments_3p33.flyer) | 16 | 16, 16, 15, 14, 13 | 72 | PL16 with 6 segments |
| 3.57 | [3](../../../bank/pl23/three_segments_3p57.flyer) | 23 | 23, 22, 20 | 64 | fewest blocks 120 (PL21) |
| 3.75 | [3](../../../bank/pl28/three_segments_3p75.flyer) | 28 | 28, 28, 28 | 81 | fewest blocks 97 (PL24) |

With so few segments uneven words (at 3 bps: move, move, wait, move, wait) are lighter than all moves in a row. Two segments were not possible at 3.57 and 3.75 bps, by the rules of the
constructor. Only moves at even ticks; at 3 bps odd ticks add nothing with 2 or 3 segments. Not all sets of 4 were built at 3.57 and 3.75 bps. A human flyer had 3 bps at PL12 with 7 segments.

## Unusual cycles (2026-12-17)
The usual cycle has 2m + 4 ticks for m moves: a piston fires for 4 and is moved for 2 each. Other cycles work too; how each was made to work is in [GAPS.md](GAPS.md), rounds 8 to 19, 24 and 25.
- **Shorter cycles** (1 move in 5 ticks): a piston fires once in several cycles. They are built as one long cycle.
- **Longer cycles** leave idle ticks. The power of a piston has to be gone when it goes back in, and in a cycle with an odd number of ticks often no power block leaves in time. In the simulator a piston
  just stays out as long as it has power, so now it may wait up to 3 ticks for that. Smallest example: B>A, A<B, A<C with 1 move in 7 ticks.
- **Pistons carried by others.** Any segment that moves at the right tick can carry a piston for a part of the cycle, as long as the segment at the start of the arrow brings it. This works at every speed
  and gives a timing to most graphs that had none. It costs about 2 blocks per carrier, so it does not make light flyers lighter. Segments of the usual words move in step or not at all together, so they
  can never take turns: either their glue is beside the piston all the time or never.
- Pushers in random order must be of one arrow. Pushers of different segments cannot wait for each other.
- **Odd cycles at speed.** [40/13 bps](../../../bank/pl18/ring13_40_13.flyer) (4 moves in 13 ticks) at PL18 with 13 segments: all have the word 1010101000000, one at each of the 13 start ticks. Before: PL39 with 26 segments.
  [30/11 bps](../../../bank/pl11/eight_segments_30_11.flyer) (3 in 11) at PL11 with 8 segments, [PL12](../../../bank/pl12/seven_segments_30_11.flyer) with 7. Such a set is found by taking every start tick of one word and
  letting the builder pick the arrows; then `word_evolve.mjs --any --start FLYER` makes it smaller and lighter.
- The estimate is still lower than what is built: by 1 to 2 where the two segments of an arrow do everything themselves, by 2 to 4 where others carry pistons.

## What does not help (2026-12-16)
- At 3.33 bps (2026-12-17): placing whole segments exactly with a solver (one or two are already the best possible, three are too many for it); sliding a group of pistons with
  its glue by one block; a price that is flat below the PL that is aimed for (0.1 PL lighter at best).
- Sliding a whole part of a flyer by one block: of 6700 tries 3 made it lighter. The flyers are packed tightly.
- More than two materials: pretending that different segments never stick gives 361.5 instead of 363.5 over the 25 test graphs.
- Slower than 2.5 bps: the lightest flyers at 2 bps are PL7 and at 1.82 bps PL9 (2 pistons per segment are needed above 1.67 bps). All sets of 2 to 4 words were built for 2.5, 2.22 and 2 bps.

- Pistons that take turns, but brought by different segments (two segments that start together bring two each): on paper 12 blocks per segment at 3.33 bps, but
  built it is no lighter (25 test graphs 364.0 instead of 363.5; six segments in pairs PL16 both ways). Dropped.
- Segments at the back that are only pulled: possible at 3.33 bps with two of them, starting 2 ticks apart, and four in front (starts 0, 2, 8, 10, 4, 6; no
  loop of pushes). It flies, at PL17-18 with 6 segments; the wave gives PL16.

## A lighter chain segment
On paper a segment of the chain at 3.33 bps weighs 10: five blocks of glue in a plus, a power block behind the middle that fires all four pushers, and the four
pistons it carries. Nothing in the physics forbids it. The builder gets to 11 (front) and 12-13.

## Does it always build, and how good is the estimate (2026-12-16, 16:30)
Random connected graphs of 2 to 7 segments with 2 to 4 moves per cycle, every segment moved by 1 to 3 partners:
- **All 1400 that have a timing were built**, with short builds (10,000-25,000 steps) and no error.
- Built minus estimated PL: 0.2 on average at 2 moves per cycle (at most 3 lighter, 3 heavier), 2.1 at 3 moves, 2.8 at 4 moves (up to 9).
- The glue hardly depends on the graph: 5.5 blocks per segment at 2 moves, 9.3 at 3, 13.3 at 4, whatever the mix of pushes, pulls and partners (spread 0.6, 0.9, 1.5).
  The estimate thinks it does. It also lets a push and a pull share one block of glue; record flyers do that for a third of their pulls, random ones for a sixth.
- Simple formulas in the number of moves, riders and segments come out just as well as the estimate, not better. So this gap is acknowledged: a build of a second says far more.
- Against the bank (97 flyers up to PL30, 2026-12-17): the estimate is above the real PL for 15 of them, by 1 or 2, and by 3 or 4 once each. These flyers are unusually compact: four pushers around one
  redstone block (5 + 1 blocks where the estimate counts 7 + 2), or pulls that share glue. Counting every segment that light makes the estimate much too low for everything else.
- Later that day two causes were found after all, see [GAPS.md](GAPS.md): a pull that is behind every push needs glue of its own, and a piston that touches two
  segments that move at the same tick rides with both. Squared gaps of 713 random graphs: 4186 before, 2037 after.
