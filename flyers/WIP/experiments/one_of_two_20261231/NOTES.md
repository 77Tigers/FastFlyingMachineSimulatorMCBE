# Exactly one of two stickies, by chunk order (2026-12-31)

The user's trick from 2.5 bps flyers (confirmed by the user): two stickies in two chunks (a z border between them), exactly one extends, the other is dragged along.

- Chunk 1: sticky S1 and the pusher of the segment that carries S2. Chunk 2: sticky S2 and the pusher of the segment that carries S1. All four have power in the same tick.
- Chunk 1 first: S1 extends, S2 is carried off before its turn; then S1's segment moves and leaves S1 behind. Chunk 2 first: the mirror image.
- Works in every order of chunks and of pistons within a chunk. Without the border it works half of the time.
- Each sticky and the pusher in its chunk must have the same x, else an x border comes between them once in 16 blocks and it fails half of the time there.

`demo.rs` counts it for all 256 places of the borders, 1000 seeds each (`result.txt`); `one_of_two.flyer` is the setup (not a flyer that flies).

Angry pistons: fire without power only when moved over a chunk border and only if the mover's chunk goes first, so half of the time with two chunks. Not reliable by itself.

## A flyer with it: 2.5 bps at PL11, 30 blocks (`pair_2p5_pl11.flyer`, made by hand with `flyer.rs`)

Three segments: A and B in front, T behind them; 2 blocks per 8 ticks. Per round:

| tick | what |
|---|---|
| 0 | two pushers (power: redstone on A and B) push A and B; these carry both stickies |
| 2 | the observers on A and B pulse: two other pushers push A and B again, over the border; one sticky extends, the other is dragged along |
| 4 | the observers pulse again and only reach the dragged sticky: it extends one block further on. The first one pulls T |
| 6 | the second one pulls T again; T pushes everything along that stayed behind |

So both stickies are used in every round, only their roles are random. All roles are over by the end of the round.
Checked: 16 x positions, 5 seeds each, 10,000 ticks: always back in exactly the same shape after 8 ticks. PL10 fails. Any other z position fails in the first round (`flyer.rs` prints all), so where it is built along z matters. In the bank as `pl11/either_sticky_extends_2p5`.
Not optimised: loads 11 (tick 0), 9 or 10 (tick 2), 8 (tick 4), 11 (tick 6).
The builder cannot make it: it wants every piston to do the same in every order.

## General: teams without roles (`graph-construct team`, tools/src/construct/team.rs)

Any number of pistons between segments of which only the moves are known. It follows every state that the team can get into, in every order of updates. Found with it, each only as something that pistons can do, not as a flyer unless it says so:

- 2.5 bps: the pair above. **Flown: PL10, 26 blocks, 80 of 80** (`pair_2p5_pl10.flyer`, in the bank). PL9 does not exist in 4 x 4 lanes, 4 long, with single pistons besides the pair and at most weight 3 around each piston.
- Racing at two ticks of a round, and members that may sit out: 3.33 bps mmmmww, two stickies share one move, races in ticks 4 and 6.
- Not resetting every round: two stickies that fire in turns, each every other round (2.5 bps, no coin needed; at 3 and 3.33 bps with one). At 2.5 bps no flyer at PL11 has such a pair in 4 x 4 lanes, 4 long.
- Three and more: pushers that take turns by chance, 2 to 4 of them, as the builder has them. Over the border with a shared coin: nothing found, only little tried (weight 3).

What the model takes for granted: **every segment has one fixed timing.** Below is the exception that was tried by hand.
A mistake that was in it: a team could make a move that others were said to make too.

`fit.py` finds the blocks for it: a choice of teams that make every move once, and blocks that do in every state just what the teams need. Nothing in it knows about roles or pairs. It has no slick blocks, no power through glue of another segment, and nobody pushes two segments.

## Segments that swap roles

Two twins A and B: a coin decides which one moves early. If "right first" is the mirror image of "left first", only one of the two has to be solved (`race` in `fit.py`, `--first` of the command, `swap.py`).

With 2 moves per round the race cannot be on A and B themselves. A sticky that wins pulls the first move of its segment. The loser was dragged one block, so it can only pull the *second* move of its own, and somebody else makes the first. So the race is on other segments (F and its twin) and A and B get a pusher each, which makes the first move of one and the second one of the other.
`swap4.py`: at 1.66 bps with even ticks 9 timings let these four pistons live, for example F 0+8, T 2+10, A 2+4, B 4+6 (T: something else that takes along and gives power). There all 12 moves of the six segments can be made.

## Ideas for later

- Several races with one coin: the losers of both add up as they should, as whoever moves a segment is in one half, so it only drags losers of the other half and all in the same outcome. Counting the load per outcome only helps where either half may move it, or for losers dragged in later ticks.
- Two in each half that win or lose together: one race, two shots, but its carrier may have to drag two.

## Do the tricks make records lighter? (evening of 2026-12-31 to 2027-01-01)

**A pair saves no weight.** It is two pistons for two moves, as two single ones, and in the worst case each of its carriers has to take one along. All it gives is a timing that single pistons do not have, and that is only needed at 3 bps and faster.
- In the builder there is no pair, for that reason. It would be the thing to add if a timing turns up that needs one.
- 2.5 bps: whatever a pair does, single pistons can do as light.
- In the records it fits nowhere (`cost.py`: a segment gets a pair on two carriers near it and all three are free to change): none of 30 places in the 3 bps flyer of 19 segments, none of 81 in three PL6 flyers of 2.5 bps. Two carriers have to be moved at the same tick by pistons that stand just where the stickies are, over a border: too much at once between segments that are full already.
- 3 bps, three kinds of segments (F with its twin m.m...m..., one behind them ....m.m.m.): no flyer with a pair at PL34 in 4 x 4 lanes 6 long or 6 x 4 lanes 5 long.
- Five segments at 2.5 bps (two more twins G), 4 x 4 lanes, 5 long, at most weight 3 around a piston: no flyer at PL9 for G = m...m..., m.....m., ....m.m. or ..m...m. (`five.sh`, all glue); ..m.m... and m.m..... have no answer for some or all glue.

Swapping segments: the timings exist, but no layout. F 0+10, A 2+6, B 4+6, T 2+4 in 4 x 4 lanes 4 long: already the two stickies that race cannot be there together with their mirror images, and neither can the second push of F. The lives that were allowed have weight 3 at most, so one place for glue: with 4 it is an open question.

**What did help: any graph (`exact_layout.py --any-graph`, `climb.py`).** The exact solver kept the graph. Now a few segments are free and may be moved by anything, and each step is the best there is. `climb.py --words` also lets a segment move at other times.

No record fell. Blocks too many, before and after (the best that is known for that flyer):

| flyer | goal | before | after | |
|---|---|---|---|---|
| 3 bps, 21 segments | PL9 | 13 | **10** | `near_pl9_21.flyer`, flies 80 of 80, but one segment is at 11 now |
| 3 bps, 19 segments | PL9 | 16 | 12 | `near_pl9_19.flyer`, flies 80 of 80, one at 12 and three at 11 |
| 2.5 bps, ring of 8 | PL5 | 7 | 6 | with another timing of two segments, one at 7 |
| 2.5 bps, 23 segments | PL5 | 16 | 14 | one at 7 |
| 2.5 bps, 7 segments | PL5 | 5 | 5 | over 300 steps of up to 5 segments |
| 3.33 bps, 24 segments | PL13 | 7 | 7 | about 60 steps of up to 3 segments |
| 3.57 bps | PL18 | 3 | 3 | about 50 steps, each slow |
| 2.73 bps | PL10 | 6 | 6 | |

**Closest of all: 3.08 bps (`bank/pl18/ring13_40_13`) has one single segment at 18, all others are at 17 or less.** The exact solver is too slow there: nearly every tick has a move, and setting up one question takes minutes (less since clashes are remembered per role and not per piston, but one free segment with 2 threads still gave no answer in 200 s). The builder found nothing in 130 s with any graph. This is the first thing to go on with.

Mistakes on the way: "any graph" first forbade a piston to be carried by the glue in front of it (found as it could not find the pair of the PL10 flyer again), so where the climbs before 23:25 and the first `cost.py` runs found nothing, that says nothing; what they found is fine. The old `layout.py --loose` had the same mistake.

## Goal (user, 2027-01-01): PL12 at more than 3 bps. Pistons that ride at 10 bps

The user: blocks can be moved at 10 bps, unreliably. A segment that runs ahead is hard; pulling it unreliably needs two pistons, as a pull that comes too early is lost; moving *pistons* unreliably is the other way.
A pusher cannot do it either: to push a segment again after 1 tick it has to come along with the first move, and then it is still on its way.
`fast_ride.rs`: a piston dragged by X at tick 0 and by Y at tick 1. It gets both rides if the pusher of X has its turn before that of Y, so half of the time. With two copies crosswise over a z border **exactly one of the two gets both, 1000 of 1000** (`fast_ride.txt`), if no x border can part the pushers. Y moves on time in any case.

Budget, on paper only: a shot costs 4 ticks, a ride 2, a fast one 1. Three pistons per segment at 4 moves in 13 ticks (3.08 bps) need 4/3 * 4 + 4 * 2 = 13 1/3 ticks each, so one fast ride in three rounds per piston is enough, and the coin gives one in two. At 12 ticks (3.33 bps) it would take 4 in three rounds.
Above 3 bps every segment needs 4 pistons without this, and that is the weight.

**No: three pistons cannot do it reliably.** `budget.py` gives them all there can be (something to ride on in every tick, a free choice of the side, they know the coin) and follows every state. It agrees with what is known (3 pistons: 3 bps yes, 9 ticks for 3 moves no; 4 pistons: 3.33 bps yes). Best chance to break per round:

| | pistons that fire in the tick in which they get free: no | yes (`--angry`) |
|---|---|---|
| 4 moves in 13 ticks (3.08 bps), m..m..m..m... | 1/16 | 1/64 |
| 3 moves in 9 ticks (3.33 bps), m..m..m.. | 17 % | 4 % |

Six timings of 3.08 bps done without and five with `--angry`; the others were not finished. Why: between two shots of a piston there are 3 rides and the 4 ticks of the shot, 10 ticks, four times per round, so 40, and there are 39. The lucky one of two saves a tick, but the segment cannot move again for 2 ticks, so the other waits as long.
The 5 bps design of October (`git show f8796bcc:flyers/WIP/experiments/five_bps_20261007/FINDINGS.md`) is this with a great many spare pistons: two segments take turns in every tick, and a piston goes from one to the other if it is lucky. 32 pistons per side ran 20 times 10,000 ticks, but bad luck for long enough stops any number of them.

## Going up

The user's idea: chunks are columns, so a flyer that goes up never crosses a border, and every piston stays in its chunk for ever. `upwards.py` turns a flyer, `upwards.rs` flies it: the 3.33 bps PL14 record with 21 segments goes up as fast, for all 256 places of the borders with 3 seeds each.
Then what races no longer has to be at the same place along the flight. In the records a pair still fits nowhere (`cost.py .. up`: 45 places in the 3 bps flyer, 25 and 65 in two at 2.5 bps, 14 at 3.33 bps; a segment and two carriers free). Flyers made for it from the start were not tried.

`graph-construct team --up` and `fit.py --up`: the halves of a team stay apart wherever they are. At 2.5 bps a pair gives **PL9 going up** (`up_2p5_pl9.flyer`, 24 blocks, 768 of 768 with its border, it breaks with others), where sideways PL10 is the least in the same box.
PL8 does not exist with 3 segments that a half turn maps onto each other (boxes 4x4x4 and 6x4x4), nor with 5 as far as tried. That is no record: PL6 exists without pairs.

**The user's graph** (two equal push-pull chains in two chunks, A at the back and I in front shared by both, the coin at both ends): `ladder.py`. At 2.5 bps it has one timing: the segments take turns with `m.m.....` and `....m.m.`, so the chains can have any length. That is the PL5 chain of `middle_20261227`, whose ends could not be closed
before. By the count of pistons PL5 is possible everywhere if I also pulls F and G once, instead of two pushes by D and E. PL6 in tight rooms around the offsets of that chain: impossible (4 rooms and glue choices, 15 to 46 s). PL14 in the same rooms: no answer in 200 s, so this solver is too slow for 8 segments.
Next: pairs in the builder itself, for flyers that go up.

## Pairs in the builder (2027-01-01)

`graph-construct build` knows pairs for flyers that go up (a line `up` in the timing, [docs](../../../../docs/CONSTRUCTOR.md)): what the pistons can do comes from the team model, the builder places them so that there is a place left for the chunk borders. It reads `up_2p5_pl9.flyer` back with its pair.
**The user's graph: PL7 in 7 s from nothing**, 768 of 768 with its borders (the exact solver gave nothing in 200 s). The user built PL7 by hand, with 4 glue in the bottom segment; the builder gets that one to 6: 3 glue in an L, no power block, 3 pistons.
`variants.py`: every way to share out pushes and pulls. All end at PL7. The nearest to PL6 has two chains that differ (pushes per level 1 1 2 and 1 2 2): 3 blocks too many in all of 8 seeds (`two_chains_2p5_pl7.flyer`). Pushed twice at the first level: PL9.
Found on the way: pushers in front can take turns by chance although F and G are two arrows. The builder did not know that (one arrow from a dot could), now it does.
From those flyers `explore --keep` (all segments stay) gets to 2 blocks too many for PL6 in 30 s; without `--keep` to one block too many, but with 4 segments and no pair.

Sideways, old builder against new one, 40 seeds of 20,000 steps on `special_front_20261228/diamond.t`, where two arrows can now share a column: better 13, worse 21, PL14 or less 15 against 13 times, the only PL13 is from the new one. That may be chance; more choice for the same steps can also cost a little.

## Can pairs bring PL12 above 3 bps? (night of 1 January 2027, [plan](PLAN_PL12.md))

**Which pairs exist.** The first list (the whole team model for every two words, an hour of computing for 3.33 bps) only knew power from the victim and the carriers. Now the movements give the candidates and the team model only checks those (`team::racers`, `graph-construct pairs 4 12`): **1.3 s instead of an hour, and 33 pairs instead of 10 that the builder could use**, as power may come from any segment. There are 8 at 3 bps, 246 at 3.08 bps, none for three moves in 9 ticks.
At 3.33 bps a pair can pull the moves 1+2, 2+3 or 3+4 of `mmmmww`, each with another rhythm of the carriers. `mmwmmw` can get all its moves from two pairs. So a back that nobody pushes and that is pulled by two pairs exists.
**Not possible: a ladder with a pair at every level.** When the carriers go, it has to be known in which chunk that is done, and if a pair moves them that is decided by chance. (The builder found nothing for such a ladder, and this is why.)

**Graphs with pairs.** The estimate, its timing search and `breed.py --up` know pairs now; the user's graph gets PL7 from it, which is what it was built at. `onpaper.py` climbs in `burden` without building anything, with and without pairs, 9 minutes each, 6 sizes (lower is better; the PL14 records are at 19.6 to 19.9):

| segments | without pairs | with pairs |
|---|---|---|
| 8 to 10 | 19.58 | 18.40 |
| 11 to 14 | 18.87 | 18.41 |
| 16 | 19.65 | 19.05 |
| 20 | 19.51 | 19.31 |
| 24 to 26 | 19.82 | 19.47 |

So on paper pairs help, half a PL or so. **Built they do not:** the best 24 graphs with pairs are at PL17 to 19 (40,000 steps, 2 seeds), the best 12 without at PL15 to 17.
Half of that is the rule for the chunk borders: without it (`NOBORDER`, such flyers do not fly) the same graphs are 0.8 to 0.9 PL lighter, also after 120,000 steps (six seeds of each, two graphs). Each carrier has to reach over the border, as its piston is on one side and what moves it on the other.
With all that, pairs are no way to PL12 at 3.33 bps. They close chains that could not be closed, but the back stays at 15 or more on paper.

## 3.08 bps is the better place to look (1 January, 05:45)
`breed.py` only ever used half of the timings at 4 moves in 13 ticks: it asked for words with moves on even ticks, and in an odd cycle every segment gets to odd ticks. With all 182 words `onpaper.py` gets to a burden of 17.36 with 8 segments (18.87 is the best at 3.33 bps without pairs), and built that gave PL17 at once and **PL16 with 8 segments** with 100,000 steps (`bank/pl16/eight_segments_308`, 80 of 80; the record was PL18).
4 in 13 is the only speed between 3 and 3.33 bps that 4 pistons per segment can do with one shot each: a piston needs 4 ticks for its shot and 2 per move.

**On from there (07:05): PL15 with 9 segments** (`bank/pl15/nine_segments_308`). The way: climb in `burden` from the best small graphs without a limit on the size (`START=LOG onpaper.py`, burden 17.14 with 11 segments), build the best sixty once with 30,000 steps, then the best twelve twice with 120,000. All in about 20 minutes.
Large graphs took minutes to plan (up to 45 different timings in one graph): most of it went into trying all power for glue that does not fit anyway. Left out now, twice as fast with exactly the same plans.
