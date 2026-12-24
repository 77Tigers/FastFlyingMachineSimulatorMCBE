# Graphs written by hand (2026-12-24)

Goal (user): write many graphs by hand, no generator, build them, and keep the most interesting and the most
promising. All are 4 moves in 12 ticks (3.33 bps), where the record is PL15.

280 graphs written, 250 built: round 1 is `batch1.txt` to `batch4.txt` (138, 112 built), round 2 is `batch5.txt` to
`batch11.txt` (142, 138 built). The ones worth keeping are in `best/`.
`python run.py EXE OUT SECONDS FILE..` builds a file of graphs with `graph-construct`.

**PL15 is not broken; four new graphs equal it, one with only 6 segments.** The twelve flyers in `best/` pass all 80 cases at full speed. Banked: `h1_len3`, `h1_len8`,
`u_two_h1_ahead1`, `loops3_rear_pushes_one`, `heart3`, `heart_ring_drive`, `chain13_start_open`, `mutual2_pull4`, `y_two_backs_long`.

Notation: words `A` = mmmmww, `K` = mmmwmw, `G` = mmwmmw, the number is how many slots of 2 ticks later. Then, for each
segment, who moves it: `3p2` = segment 3 pushes it twice, `3l1` = segment 3 pulls it once.

## Promising

| Graph | PL | Loads | Steps |
| --- | --- | --- | --- |
| `tails_4_4` | 15 | 15 x6, 14 x6, 12, 12, 9, 9 | 1.2 million |
| `tails_5_5` | 15 | 15 x10, 14 x4, 13 x4 | 400,000 |
| `chain13_start_open` | 16 | 16 x3, 15 x3, 14 x3, 13 x3, 12 | 1.2 million |
| `tails_3_2`, `tails_4_3`, `tails_pulled_near`, `screw_long_tails` | 16 | | 80,000 to 400,000 |

- **Tails.** A core where every segment is both pushed and pulled, with chains hanging off it. In a chain each segment
  gets all four pushes from the next, and the last segment moves nobody. The ends stay light (9), the core stays at 15.
- **Chain with a ring at its end.** An open chain: each segment gets 3 pushes from the next and 1 pull from the previous.
  After 80,000 steps only the ring that closes it is heavy (17, 16, 16, the rest 10 to 13). A longer build spreads the
  load: PL16. A ring of 6 or 9, or a ring that only pushes, gave PL17 to PL19, but in builds of 20,000 to 80,000 steps.

## Interesting

| Graph | PL | Why |
| --- | --- | --- |
| `heart3` | 22 | three segments: a mmwmmw one and two opposite mmmmww ones that help each other |
| `heart_ring_drive` | 19 | two mmmmww rings half a cycle apart, joined by one mmwmmw segment |
| `mutual2_pull4` | 24 | only two segments, both mmmwmw, moving each other |
| `g_belt_hanger` | 18 | a mmwmmw segment moved by two separate mmmmww rings |
| `k_guest_works` | 18 | a mmmwmw segment inside a mmmmww ring |

Rings with phases an odd number of ticks apart almost never build; `gaps2325_ring4` does, at PL52.

## Round 2: make the chains help the core, small cores, two loops

What the core of the screw costs: two busy segments make 7 moves per cycle for others (4 is the average), and four
"gluey" ones make 3 but have 10 to 11 glue. (The two tries of round 1 helped the chains, not the core.)

| Graph | PL | Loads | Steps |
| --- | --- | --- | --- |
| `h1_len3`, **6 segments** | 15 | 15 x4, 14, 13 | 400,000 |
| `h1_len8`, 11 segments | 15 | 15 x4, 14 x3, 13, 12, 11, 10 | 500,000 |
| `base_tails_3_3`, 12 segments, to compare | 15 | 15 x6, 14 x4, 12, 12 | 400,000 |
| `hubs1` (= length 4) | 16 | 16, 15, 14 x4, 13 | 400,000 |
| `h1_len5` | 16 | 16, 15, 15, 14, 14, 13, 11, 10 | 400,000 |
| `s_len11` | 16 | 16, 15, 15, 14 x3, 13, 13, 12 x4, 11, 10 | 400,000 |
| `chain_relief_far` | 16 | 16, 15 x4, 14, 14, 13 x4, 12, 11 | 400,000 |
| `v_ahead1_leaf`, two loops | 16 | 16, 16, 15 x6, 14 x3, 13, 11 | 400,000 |
| `u_two_h1_ahead1`, two loops | 16 | 16 x3, 15 x5, 14 x3, 13 | 400,000 |

- **One busy segment instead of two** (`h1_*`): a ring of three with one chain hanging off it. The start of the chain and
  the segment after it pull the ring. The best shape found: only the ring and the start of the chain are heavy.
  Other seeds with 1 million steps: `h1_len3` twice PL16, `h1_len4`, `h1_len5` and `h1_len6` PL16, `h1_len8` PL15.
  Nine more builds of 300,000 steps: `h1_len3` and `h1_len4` three times PL16 each, `h1_len5` twice PL16, `h1_len8` PL15.
  In most of them only one segment is at 16. `h1_len8` was PL15 in four of five builds (best: 15 x4, 14 x3, 13, 12, 11, 10), `h1_len3` in one of six.
- **Three busy segments** (`hubs3`): PL16 with 80,000 steps. No better than one or two.
- **The end of a chain does the push of a busy segment** (`b_*`, `c_*`): PL18 to PL20. Closing a chain into a loop costs more
  than the relief gives. The end doing one pull (`a_*`): PL17 to PL19. Most of these had 20,000 to 80,000 steps, but
  `base_tails_3_3` gets there faster.
- **Fewer pulls** (`d_*`, `nohubpull_*`): PL16 to PL18. The pulls are needed.
- **The chain takes one push from a gluey segment** (`s_*helps*`): PL16 to PL21, worse.
- **The user's two loops, one ahead of the other** (`loops*`, `two*`, `u_*`, `v_*`): it works. Two rings of three joined by a
  single arrow: PL18 (`loops3_rear_pushes_one`, `loops3_ahead1_one`). Every extra connection makes it worse, up to PL26.
  Two `h1` flyers, one 2 ticks ahead, joined by one pull: PL16, also with chains (`v_ahead1_front_long`).
- **A pull from far away** in the long chain (`chain_relief_far`, 7 pulls 11 instead of 10): one segment at 16.

## The back pulled, the front pushed (the user's idea, `batch12.txt`)

- In `h1_len3`, `h1_len8` and the PL15 screw nothing in the back half gets more than one pull. The rearmost segment is
  pushed 3 times by a segment ahead of it, which has to reach around it. These two have the most glue (10 and 11 cells).
- A mmmmww segment `A_j` can pull another one only at slot j-1 (simple pistons). So four pulls for `A0` need `A1`, `A2`,
  `A3` and `A4`: segments an odd number of slots apart. A chain of pushes stays on even slots, so it takes two chains one slot apart.
- `y_two_backs_long` does that: two backs, 4 pulls each, all others 4 pushes, nobody is pushed from ahead: **PL17**
  (17, 16 x6, 14), 8 segments, 400,000 steps. Separate roles before: PL22. Without the extra ends PL19, with longer chains PL18.
- Half way (the back gets 2 pulls and 2 pushes): PL16 with 11 segments (80,000 steps), PL17 with 6.

## Round 3: one hour (2026-12-24, 02:40 to 03:40)

Goal: PL14 at 3.33 bps, and new shapes. Rules: graphs written by hand, bank what is novel after the 80 cases.

194 graphs written (`batch13.txt` to `batch28.txt`), 191 built. PL14 not reached; ten new shapes banked.

| Lead | Status |
| --- | --- |
| 4. mmwmmw (and mmmwmw) segments that pull more than once | done: 3 segments at PL17, a new core at PL16 |
| 1. The back pulled, the front pushed: spread the pulls | done: PL17 stays the best |
| 2. The two backs share: the front one is pushed too | done: PL18, worse |
| 3. The back of the PL15 flyers gets 2 pulls and 2 pushes | done: worse, PL16 to PL17 |
| 5. The ring of three of `h1` at 14 | half: only the back or its pusher at 15, see below |

**The table of `moves_table.py`** says which moves one segment can push or pull of another (the earlier "a pull gives 1" was too
strict). A mmwmmw segment `G0` can be pulled twice by `A2` and twice by `A5`, and all four times by `G1`.

**mmmmww: the loop at the back**

- *Pull the start of the chain too.* `h1_len8` with 3 pushes and 1 pull for the first segments of the chain (`e_456`): PL15 with
  only two segments at 15 in all four builds. Always the same two: the back, and the one that pushes it from ahead.
- *A loop of 6 instead of 3* (the user: cut a copy and join them back together). The screw is that. With the chains pulled
  as above (`sc_78`): two at 15, eight at 14, six at 13, lighter than `e_456` as four core segments share the problem. Every
  segment has the same kinds of partners as in the loop of 3, so the gain is room. Which arrow is crossed matters little: PL15
  for most (`q_x_*`). A loop of 9 (`q_loop9`): PL17 after 200,000 steps. It is no longer: `sc_78` (two chains of 5) is
  18 blocks long with 216 blocks, `e_456` (one chain of 8) 28 long with 147 blocks.
- *What holds PL15.* The pusher of the back is a straight bar of 10 glue (2 behind, 4 between, 4 in front) with 1 power and 3
  pistons: 14. In `sc_78` a fourth piston rides along at one moment, when the update order lets the bar move before the
  busy segment. In `q_78_len7`, seed 47 it does not (14), but there the backs have 11 glue: 15. PL14 needs both at once.
  `sc_78` itself does both, in different builds: seeds 82 and 85 have the backs at 14, seed 83 the pushers (700,000 steps).
- Chains of 6 to 8 on the loop of 6 (`u_*`): PL15 in most, the core stays the only heavy part. Its pulls from the other copy with
  chains of 7 (`x_*`): PL16, or PL15 with eight at 15.
- Worse: a push less for one of the two (`i_*`), pulls at another moment than the last one (`w_slot1_*`, PL17 to PL20), pulls of
  the backs by the chain (`t_*`, PL16 to PL18), two copies one slot apart with chains pulled (`w_ahead_*`, PL16 to PL17).

**Rings with mmmwmw**: PL19 to PL24, a loop of 5 that goes around twice (`l5*`) PL19 to PL22.

**mmwmmw**

- `n_core`: **3 segments, PL17** (17, 16, 16). `G1` pushes `A0` and `A3` four times each, they push it twice each. Before: PL22
  (`heart3`), PL19 (`g3`, where the mmwmmw segment is only pulled and the others are only pushed).
- With two chains whose starts also pull each other (`n_cross`): PL16, 9 segments, two at 16, the middle at 14. 7 segments
  (`o_cross_short`) also PL16. The two heavy ones have 9 glue, 1 power and 6 pistons.
- One back and one chain, nobody pushed from ahead (`oa5`): 5 segments, PL18. The chain goes through one mmmwmw segment.

## Round 4: until 2026-12-24 12:00

Goal (user): PL14 at 3.33 bps, then PL13, or PL9 at 3 bps; any interesting research progress counts. Rather improve the builder than
build flyers by hand. Explore many directions. Merge into master only with the user.

| Lead | Status |
| --- | --- |
| Why does the builder never get both pairs of `sc_78` at 14? Compare seeds 82 and 83 | done: back + pusher stay at 29, see below |
| PL9 at 3 bps: several copies, a back that is only pulled (`batch34.txt`, `batch36.txt`) | done: PL11 |
| The mmwmmw core in several copies (`batch37.txt`) | done: PL16 |
| PL14 at 3.33 bps: move one block of work from the pusher of the back to the start of the chain | stuck: 14 14 15 13 in 40 long builds |
| The fewest blocks at 3.33 bps and 3 bps (`small.py`) | done: 25 and 23 |
| m moves in 2m + 4 ticks with one rule (`nk.py`) | done: lower PL for m = 6 to 14, not for 15 and more |
| Three segments for every m (`trio.py`) | done: up to m = 100, 4.90 bps, all banked ones 80/80 |
| Improve the builder in general, measured with `graph-construct race` | todo |
| **PL14 again (user, from 08:50 on): busy + back + pusher weigh 43 at least, 42 is needed.** 1. the piston that rides along; 2. a block that is no glue at that spot; 3. work for the glue that only connects; 4. split the busy job over copies; 5. solve the three exactly | not reached: 5 is done for the two best near misses, PL14 is not possible near them; 1 to 4 did not get the core below 43 |
| **A different kind of back at 3.33 bps**: not the loop of three pushes (43), whose neighbourhood is proven empty. First: write down every core of up to five segments with its bridge (3a - b - 2w) and its pistons per move, and only build those whose pistons are level | open |
| PL18 at 3.57 bps: the core of the PL19 flyer is 19 19 19 18; ask the solver about it first | open |

New in `run.py`: `name*4:` is four copies in a round (`2<p3`: segment 2 of the copy before, `2>p3`: of the next one); `3p` without a number
leaves the count to the builder; B = mmmww and C = mmwmw are the words of 3 bps. `moves_table.py EXE 3` has the table for those.

**Several copies.** One loop of 3 or 6 can be cut and joined to a loop of 12: four copies, each a quarter turn of the one before.
The builder finds that symmetry by itself, so 32 segments build as fast as 8. `loop12_5_2` (32 segments): PL15 in 2 to 30 seconds,
banked as `loop_of_12_quarter_turns`. The load per copy (busy, back, pusher | chain) is `14 14 15 | 13 14 14 13 13` at best.

**Why not PL14.** The back and the segment that pushes it from ahead weigh 30 together in the loop of 3 and 29 in loops of 6 and 12, in
every build. Either one can be 14. The start of the chain moves like the pusher and is at 13, so there is room, but:

- Arrows without counts (`batch31.txt`), where the builder may share the pushes between the two: PL15 too, on average heavier.
- The start does one or two of the pushes on the back, or the back gets a second pull (`batch32.txt`): PL15 to PL18.
- mmmwmw for the pusher: PL18. For the busy one or the start those pushes are impossible.

**More steps beat more seeds.** `j_base_x4`: 12 seeds of 10,000 steps gave PL15 once and PL16 to PL18 otherwise; 3 seeds of 60,000 steps
gave PL15 three times.

**A squeezer that takes out pistons of one heavy segment wherever they are** made no difference with 5, 15 or 40 turns. Dropped.

**A loop of six mmwmmw segments** (`batch33.txt`), each moved by the next one only. All 14 ways to mix pushes and pulls fly, also only pulls
(PL24, 20,000 steps). Only pushes is the lightest: PL20. The idea was that pulls go back and so save reaching around; they do not.

**A back that is only pulled, at 3.33 bps** (`batch35.txt`): K4 is the bridge from even to odd slots, so one back can get all four
pulls: PL18 with 11 segments. The early pulls are what makes it heavy.

### Rows done after that

**3 bps** (`batch34.txt`, `batch36.txt`, `trees38.txt`). A back that is only pulled, at slots 0, 1 and 2 by three segments of the chain that it
starts itself, beats a loop of five that is pushed all around: PL11 to PL12 against PL12 to PL13 at equal effort. Four copies (36 segments) and
one with 13 segments get PL11 (banked). No PL10 or PL9. In the PL10 flyers all segments are at 7 to 10, 9.6 on average, so PL9
needs another idea, not another round of these.

**mmwmmw cores in copies** (`batch37.txt`): 2 and 4 copies, PL16 and PL17, the same as one. Two joined cores are a ring of 6 at PL17.

**Changing graphs automatically** (`evolve.py`, `top.py`): changes the graph of one copy, builds all copies, keeps the light ones. 405 tries from the
loop of 12 and 789 from the hand graphs of one copy: nothing lighter than the hand graphs, only the same graph with pulls to another copy. So these graphs
are a local optimum for changes of one or two arrows, segments or words. At 3 bps (671 tries) the best has fewer pulls at the ends of the chains.

**Words with odd gaps** (`all_words.py`, `batch39.txt`). All 10 words of 4 moves in 12 ticks, and who can move whom. 2325 (moves after 2, 3, 2 and
5 ticks) can push all moves of a mmmmww segment 3 or 8 ticks earlier, and is pushed twice each by those 4 and 9 ticks later: the same two. That is a
core of three like the mmwmmw one. PL20 with 3 segments, PL18 with 6 to 8 (`evolve.py`), 2 or 3 worse than mmwmmw. Two banked.

**Loops without a chain** (`batch40.txt`): all segments carry 4 pistons and get 4. PL17 with only pushes (loop of 12), PL18 with a pull each. The chains are
what makes PL15: they take over the pulls and are light themselves.

**Between 3 and 3.33 bps** (`batch41.txt`, `batch42.txt`)

- 13 ticks, 3.08 bps: the graph of the PL15 flyers with one lag of 5 ticks instead of 4: PL21, most lags cannot be built. The PL18 one stays the best.
- 22 ticks, 3.18 bps (mmmmww mmmww): flies, PL41, 7 pistons and 7 power blocks per segment. **A gap in the builder**: a piston fires once per
  cycle there, but here the pistons of the first three moves could fire again 12 ticks later, so 4 would do. Not worth fixing for a low PL: with
  4 pistons per segment it still cannot be lighter than 3.33 bps, which is faster.

**The fewest blocks** (`small.py`): every pair and every trio of segments with 4 moves in 12 ticks, with any arrows: 473 pairs, of which 4 fly, and 16,600
trios, of which 53 fly (1,000 steps each, 2 minutes in all, so more may fly). The builder ran with a price growth of 1.05 instead of 1.4 to 1.6 and the total weight first,
which is what makes flyers small. Two mmwmmw segments fly at **3.33 bps with 25 blocks** (before: 40), PL23; at 3 bps two segments with 23 (before: 25).

**m moves in 2m + 4 ticks** (`nk.py`): one rule for every m, taken from the PL15 graphs at 3.33 bps (m = 4). A loop in which each segment is
pushed m - 1 times by the one 4 ticks later and pulled for its last move by the one that it pushes itself; a chain starts beside the last but one and
takes over the pulls of 2 or 3 segments of the loop. The loop closes after the first n for which 4n is a multiple of 2m + 4.

| m | bps | lowest PL before | now | segments | steps |
| --- | --- | --- | --- | --- | --- |
| 5 | 3.57 | 20 | 20 | 24 to 28 | 200,000 |
| 6 | 3.75 | 23 | **22** | 44 | 200,000 |
| 7 | 3.89 | 30 | **27** | 14 | 500,000 |
| 8 | 4.00 | 33 | **30** | 12 | 120,000 |
| 9 | 4.09 | 37 | **35** | 14 | 120,000 |
| 10 | 4.17 | 42 | **38** | 11 | 120,000 |
| 11 | 4.23 | 44 | **42** | 16 | 120,000 |
| 12 | 4.29 | 48 | **45** | 14 | 120,000 |
| 13 | 4.33 | 52 | **51** | 20 | 120,000 |
| 14 | 4.37 | 57 | **53** | 13 | 120,000 |
| 16 | 4.44 | 62 | 64 | 12 | 120,000 |

The old ones have 460 to 3,000 blocks from m = 7 on, the new ones 350 to 980. For m of 14 and more a price growth of 1.07 to 1.25 instead of 1.4 to 1.6
gives 2 to 3 PL less in short builds (6 seeds); for m = 12 it is 1 to 2 worse.

**Three segments for every m** (`trio.py`). The lightest trio that `small.py` found at 7 moves in 18 ticks and at 8 in 20 is the same one, and it goes on for ever:
A moves at 5, 7, .. 2m + 3; B at 1, 5, 7, .. 2m + 1; C at 1, 3, 9, 11, .. 2m + 3. `trio.py M` prints the timing with all arrows. It built for every m tried from 4 to 100. About 8 blocks per
move, and PL about 5 m:

| m | 4 | 7 | 8 | 10 | 14 | 20 | 30 | 100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bps | 3.33 | 3.89 | 4.00 | 4.17 | 4.38 | 4.55 | 4.69 | 4.90 |
| blocks | 43 | 60 | 76 | 91 | 127 | 172 | 252 | |
| PL | 24 | 39 | 43 | 51 | 76 | 104 | 143 | 520 |

The fastest in the bank was 4.69 bps with 1,723 blocks. Two segments do this up to m = 6 (3.57 bps: 35 blocks, 3.75 bps: 40): both move with two
pauses of 4 ticks that split the moves in about halves, the other one 4 ticks later. From m = 7 on two segments cannot carry each other's pistons.

**Plans for long cycles** (branch `builder-long-cycles`). A pusher in a column may have power only while another one of the column fires. The planner tried
every subset of the moves of an arrow and saw that at the end. Now it drops a subset once the ones that have to fire are not left. Trio, m = 16: 116 ms to 25,
m = 20: 1.6 s to 46 ms, m = 25: 53 s to 84 ms, m = 100: 6 s. The same flyers in 70 other timings, no difference in time there.

**Glass in the bar of the pusher** (`glass.py`): the pusher of the back has 14 blocks and a fourth piston that rides along at one tick, as it sits beside its bar
then. Glass does not stick to pistons, but no glue block of that flyer can be glass: the bar is dragged from its front end, and glass does not pull.

**A solver instead of random changes** (`tools/exact_layout.py`). It takes a flyer, lets some segments change all at once (any cell near them may be glue,
power, an observer or a rod, any piston of the plan may be anywhere near), and says whether they fit under a push limit. "INFEASIBLE" is a proof for that
neighbourhood. It has the physics of `construct/physics.rs` (loads, power through others, terracotta), and gives the same loads as the simulator for all
flyers tried. What it found on 2026-12-24:

- **The wrap.** In any loop of pushes that goes once around the cycle, the segments together reach back 4 blocks, plus 1 per push: 7 for a loop of 3. That is
  glue which does nothing but connect. Pulls go the other way, but are heavier for other reasons (`batch33.txt`).
- **What holds PL15 is power, not room.** Near misses: `j_busy_by_next*4` (13 14 13 14 **15** 14 13 13) and `j_join_busy*4` (14 **15** 14 13 14 14 13 9), one
  segment out of eight types at 15, the pusher. With one rule left out at a time, PL14 is possible at once without the rule that pistons need power, and still not when
  blocks may touch each other, or pistons may get in the way. It is the power for the three pistons that push the pusher itself, which has to come from a block of
  the pusher: the busy segment that brings them moves along with them, so its power would be there too early as well.
- An early version of the solver said "infeasible" to everything with `--hard` (a bound of 0 on the size); nothing in these notes comes from that one.
- **A gap in the physics of the constructor**: an observer or a rod right in front of a piston, facing it, counts as power for it. It is not: a piston gets none from its front.
  The builder never places one like that. Not fixed there. What it takes: `Atom::Point` has to know at which side its observer is, `World::feeds` then leaves out the
  front, and the tables of `build/tables.rs` (one number per segment for a `Point`) need one per side.

### Where the weight comes from (10:40 to 12:00)

**Proofs, more of them** (`exact_layout.py --hard --relays`, near 1, shift 2). "Not possible" means: with those segments free and all others as they are.

- 3.33 bps, PL14, the four near misses (`j_busy`, `j_join`, `g5`, `j_pusher`): the pusher with any one of its 7 partners: not possible. With two partners: not possible
  for the trios without the back (`j_pusher` not finished); open with the back.
- **The whole core at once** (`j_join_busy_x4_21`, all four copies the same): busy + back + pusher: not possible (91 s). Pusher + back + chain start: not possible (64 s).
  All four of them: not possible (105 s). The core of `j_busy_by_next_x4_22`: not possible (258 s).
- 3.57 bps, PL19, `wave11_3p57`: the segment at 20 with any other one: not possible.
- 3.89 bps, PL26, `loop_of_9_and_chain_389`: open after 6 minutes.

**An extra segment per copy that only brings power** (60 graphs, `help/`): PL15 at best, heavier than without.

**The average load is exact** (`tools/riders.py`). A piston is carried once for each move of the cycle, so average load = (blocks + pistons) / segments. That a
segment needs m pistons is in the [notes of 16 December](../graph_constructor_20261216/NOTES.md); written with the speed v it is **2v / (5 - v) pistons per segment**, for speeds of the
form m moves in 2m + 4 ticks. 210 of the 238 flyers in the bank have exactly that. The 19 with fewer have pistons that move two segments at once.

| moves | bps | pistons | fewest blocks per segment in the bank | together | lowest PL |
| --- | --- | --- | --- | --- | --- |
| 2 | 2.50 | 2 | 3.6 | 5.6 | 6 |
| 3 | 3.00 | 3 | 6.05 | 9.05 | 10 |
| 4 | 3.33 | 4 | 7.8 (`light_screw_19`), 8.7 at PL15 | 11.8, 12.7 | 15 |
| 5 | 3.57 | 5 | 10.3 | 15.3 | 20, now 19 |
| 6 | 3.75 | 6 | 14.6 | 20.6 | 22 |
| 7 | 3.89 | 7 | 17.0 | 24.0 | 27 |
| 8 | 4.00 | 8 | 19.8 | 27.8 | 30 |
| 10 | 4.17 | 10 | 25.3 | 35.3 | 38 |
| 30 | 4.69 | 30 | 76.8 | 106.8 | 107 |

- The lowest PL is 3.6 to 4 times the number of pistons at every speed from 3.33 bps on.
- **PL9 at 3 bps** needs at most 6 blocks per segment on average; the fewest ever is 6.05, and then all would have to be at 9 all the time. PL14 at 3.33 bps may have 10 and
  the best ones have 8.7 to 9.4. So PL14 is the better goal of the two.
- 3.57 bps had the most room: 15.3 on average with one segment at 20. That is how the PL19 below was found.

**Why PL14 at 3.33 is not a matter of total weight.** The core is always the same three: busy 7 blocks and 7 7 5 7 pistons, back 12 and 3 2 3 3, pusher 11 and 3 3 3 3:
14 + 15 + 14 = 43. With the chain segments that pull the core it is 69 for five, and 70 is allowed.

**Graphs as a linear program** (`graph_program.py`). How many segments of each kind (word, place, reach, pushed or pulled by what), with fractions, and the
lowest PL for that: any graph of any size is a solution, so it is a lower bound for the prices that go in.

- With the prices of `estimate.rs`: 12.7 at 3.33 bps. With prices that give the core above its 43: 13.5 to 14.0. So PL14 is not excluded, but there is hardly any room.
- It wants the reach spread over many segments, 2 at the back, then 1, then 0, and 3 pushes and 1 pull for nearly all.
- 30 graphs from it (3 to 26 segments) were built: PL17 to PL21, and level: 17 17 17. The real price is higher than what I put in. From 291 flyers of today:
  a block of reach costs 1.8 blocks, every source after the first 0.9, a segment that moves nobody saves 3.7. The price of closed loops of only pushes is
  13 blocks per segment, of the core above 10.

**3.57 bps at PL19** (`join357.txt`, banked as `loop_of_6_and_chains_357`, 80/80). `wave11_3p57` (PL20) with its loop of three cut and joined to a copy of itself: segment 2 is pushed by
segment 0 of the other copy. 22 segments, 500,000 steps: PL19 in one build of five, with both copies the same (19 19 19 18 17 17 17 17 15 15 13), and PL20 in the others. The single one stays at one
segment at 20 with 1.5 million steps (4 seeds). Joined at another arrow, or in four copies: PL20 to PL22 in short builds.

**A short loop for every odd number of moves** (`odd.py`), which is what `wave11_3p57` has: the back makes its last move 4 ticks late, so that the loop closes after (m + 1) / 2 segments
instead of m + 2. It flies for m = 5, 7, 9, 11, 13 and 15 at the first try, after 1,500 to 3,000 steps.

**The short loop at 3 bps** (m = 3, 92 builds, `short_loop_3bps.log`): PL12, against PL11 for the graphs of the PL10 flyers at equal effort. The rule itself needs a change there: the pull on
segment 1 has to come from segment 2. The PL10 flyers cut and joined to a copy: PL11 to PL14, average load 10.0 or more, where PL9 needs 9 or less.

At 3.57 bps the rule with a chain of 9 in two copies (`o_5_9*2`, 26 segments) gives PL19 again, in one build of five (250,000 steps). At the other speeds the short loop does not beat the bank:
3.89 bps PL28 (27), 4.09 PL37 (35), 4.23 PL48 (42), 4.33 PL57 (51), 4.41 PL67 (60), all with 40,000 to 350,000 steps.

**42 more graphs for PL14** (`batch43.txt`): PL15 at best.

- One push of the pusher comes from the busy segment of the other copy (`split_pusher*2`): PL15 in 3 of 3 long builds, but the core is 15 15 15.
- A loop of 6 of which only one half starts a chain (`one_67`): PL16. The bare half does not relieve the other one.
- Odd words in the core, as in the PL19 flyer at 3.57 bps: PL18 to PL23 with 8,000 steps, against PL16 for the usual graph.
- A second pull instead of a push, a second or third chain: PL17 to PL19 with 20,000 steps.

Five segments at once (the core, the start of the chain and the next one) and the whole of `j_join_busy_x4_21` at PL14: no answer after 400 s.

More ways to join two copies at 3.57 bps (`o_5_N*2` with chains of 6, 8 and 10, 150,000 steps): PL20 to PL22, no PL18. Joining at the start of the chain (PL27), the late move or a pull (PL22, 12,000 steps) is worse.

## Next

- `sc_78` and `q_78_len7`: the back at 14 and its pusher at 14 in one flyer.
- `n_cross`: take one or two pistons from the segments next to the mmwmmw one.
