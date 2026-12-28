# No loop of pushes: roots that are only pulled (2026-12-26, 00:40 on)

**Why.** The user: big flyers with more complicated backs, and segments that are only pulled, are what is between us and PL14 at 3.33 bps. The evidence: the best 3 bps flyers (bank, PL10, 19 and 21 segments) have no loop of pushes at all. Most of their segments are pushed twice and pulled once, and one is only pulled.
All our PL15 at 3.33 bps rest on a loop of three pushes, and of the 23,000 builds at that speed in the database only 976 had none, all of them small (5 to 7 segments, PL16 at best).

**How** (any speed, moves in a row). A push comes from a segment that starts 4 ticks later, a pull of move k from one that starts 2 k ticks later. So a chain of pushes that ends at the back needs a root there that is only pulled, by segments in front. Where 4 ticks do not lead through all starts (3.33 and 2.5 bps) there are two chains, each pulling the
root of the other. `roots.py`: chains, the builder chooses who pulls. `rules.py`: every segment is moved by the same rule; all rules estimated, the lightest and random ones built. `ladder.py`: the best rule, for any lengths.

**Found: the ladder.** Every segment pushes the next one, which pulls it back once. 3.33 bps, one short build each:

| segments | 4+4 | 5+5 | 6+6 | 8+8 | 10+10 | 12+12 |
| --- | --- | --- | --- | --- | --- | --- |
| worth (best of 2) | 18.0 | 18.0 | 16.8 | 15.8 | **15.3** | 15.8 (needs more steps?) |

More segments are lighter, as the user expected. The other rules are worth 16.8 and more; the estimate said 17.6 to 18.2 for all, too heavy for the best one (17.6, built 15.8). Letting the builder choose the pullers freely gives PL17 to 18.
The same rule: 11.0 at 3 bps (12 segments, one build; best known 9.98), 7.6 at 2.5 bps (best known about 6).

**Longer builds (120,000 steps, 3 seeds, 14 minutes in all) give PL15 straight from the graph**, no polishing: 9+11 is worth 14.68 (three segments at 15), 13+13 14.84, 16+16 14.86, 10+10 14.91. All fly the 80 cases. In the bank: `pl15/ladder_of_20_without_a_loop_333`. The record with a push loop is 14.30, after days of searching.
13 minutes of `explore` from each of three: 15.26 to 14.87, 14.84 and 14.68 stay as they are. The explorer is not the tool for this; seeds and lengths are.

**The roots are the heaviest place** (15 in both). Who pulls them: the nearest that can is best by far. If one move of both roots is pulled by the second nearest it costs 0.8 to 1.7, if all are 1.9 (9+11, one seed each). One root has to pull the other: `ladder.py .. roots` tries to spare it that.

## 01:20 to 01:45: what is heavy, and one root instead of two

- **All lengths give PL15**: most of 28 more builds with 7+11 to 14+14 (120,000 steps) are worth 14.8 to 15.5; best 10+14 with 14.80. More than 20 segments buy nothing.
- **The heavy places are always the same.** Over 46 builds the root and the third segment of each chain (it pulls the root and the second one) are 15 in most of them, the front ends 12 to 14. So it is the back that has to change.
- Another puller for one move of one root (16 variants at two lengths, 2 builds each): 0.4 to 1.7 worse, every one of them. The solver finds nothing at 14 around the best flyer either (33 sets of up to 3 segments, one block of room: all impossible).
- **One pull, one partner.** For all words with four moves (up to 3 rests) and for all with three at 3 bps, no segment can pull another one twice in a cycle, so a root has as many partners as moves (counted with `graph-construct options`, which leaves out pistons that stay out for longer or go more than one way).
- **One root is enough with a bridge** (`trees.py`): a segment such as mwmmmw is pushed three times by one family of starts and pushes the other one three times. First try, 19 segments: worth 15.75 (30,000 steps; the ladder of 20: 15.3 and 15.5). The estimate had it 0.7 lighter than the ladder; it is not.
- `breed.py`: changes graphs a little and judges them by short real builds, since the estimate cannot rank these.

## 01:44 to 02:00: how many chains (the user's questions), and the first breeding

Same tools and steps for all (`trees.py --shapes`, `wheel.py`); a shape 2:4:4 is a chain that splits after its second segment into two of four. What the best of the builds is worth:

| | roots | 30,000 steps | 120,000 steps |
| --- | --- | --- | --- |
| two chains, 10+10 | 2 | 15.3 | 14.9 |
| two chains that split, 2:4:4+2:4:4 | 2 | 15.9 | 15.6 |
| two chains that split near the front, 7:3:2+7:3:2 | 2 | | 14.9 |
| two that split at the root, 1:5:5+1:5:5 | 2 | 17.2 | |
| three chains, 7+7+7 | 3 | 17.2 | |
| four chains, 6+6+6+6 | 4 | 18.5 | 17.6 |
| six chains in a ring, 6x5 (best of 27 ways to pull the backs) | 6 | 17.8 | |

**Every segment that is only pulled costs**: it needs four partners, and has to be reached back to four times. A push needs exactly 2 rt between the starts, so 4 rt between two chains gives the same three starts again and no pullers for the moves at 1 and 3 rt.

**Breeding works** (`breed.py`, 25 minutes, 731 builds of 20,000 steps, 538 graphs): the starts were worth 15.6 to 16.1 with so few steps, the best graphs 14.96 (three builds), the luckiest flyer 14.56 with two of 21 segments at 15. That flyer has **one** root, a split right behind it, and a bridge (a segment with another word) from one family of
starts to the other: the bridge of `trees.py` and the split together, found by itself.

**Correction to the table (the user, 02:00):** many chains cannot be worse than two, as six can be three separate ladders. Indeed one of the 27 rings (120) is exactly that. 6x4 built so is worth 17.9, and one ladder of 4+4 18.0; the best ring 6x5 17.8, one ladder of 5+5 18.0. So it is the short chains that were heavy, and for four chains the pullers that `trees.py` chose, not the number of chains.
Rings of 8 and 10 are being built.

**`worth` is biased against big flyers** (the user asked). It adds up over the segments, also .1 for every one that is just at the limit. The same flyer three times in one: 14.56 becomes 15.3. 40 segments all at 14 would be worth 15.0, more than a PL15 with two at 15 among 21. Nothing was missed by it: no build in the logs at 3.33 bps is below PL15.
To do: count only the blocks above the limit, and stop at one: then a PL14 is always below 14, a PL15 always from 14 to 15, whatever the size (14.5 three times: 14.83).

## 02:10 to 02:25: one block from PL14

- `worth` is gone (it was against big flyers); `graph-construct close` says how many blocks are too many. `screen.worth` in the scripts is another formula from here on: PL15 is always 14 to 15.
- **`best/one_block_from_14.flyer`: 21 segments, one at 15, all others at 14 or less** (bank: `pl15/one_block_from_pl14_333`). Before that the best had two at 15. It is a bred graph, built with 150,000 steps, no polishing; 29 of the 30 first long builds of the ten best bred graphs are PL15.
- The one at 15 is the only root: five partners, 7 pistons (four of them pull it), 8 glue, no power. There is nothing at 14 within two blocks of room for it and up to two more segments (14 sets, all proven), and four minutes of `explore` (5 seeds, with and without changes of arrows) make the others lighter, not the root.
- Longer rings (30,000 steps): 6x8 and 6x10 are PL16, as light as ladders, as the user said.
- Second breeding (25 minutes, 30,000 steps): nothing better than the first at the same number of steps.

## 02:36: PL14 at 3.33 bps

**`best/PL14_333.flyer` (bank: `pl14/twenty_one_segments_333`), 21 segments, 11 at 14 and none above, 80/80 cases, 3334 blocks in 10,000 ticks.** Built from the graph alone, no polishing. How it came about:

1. No loop of pushes. A ladder: every segment pushes the next one three times, and that one pulls it back once (`ladder.py`: PL15 straight away).
2. `breed.py` from three ladders and one tree with a bridge, 25 minutes of builds with 20,000 steps. The best graphs have **one** segment that is only pulled (0; four partners pull it, one of which is the only one that it pushes), and behind it 7 and 4; 4 splits: it pushes 9 (the first family of starts) and 5, a bridge
   with another word, which pushes 6 (the second family).
3. `finish.py`: 400,000 steps, several seeds of the six best graphs. Two graphs gave a flyer with a single segment at 15 (one of them with 150,000 steps), and this one PL14.

## 02:40 to 03:05: other speeds

- **3 bps, towards PL9** (`breed.py`, 25 minutes, 20,000 steps): from plain ladders 603 builds, best PL11, no progress after the first quarter; from the graphs of the two PL10 flyers of the bank 318 builds, best PL11 with two at 11 (with half of its workers dead by a bug, fixed now). Long builds follow. `graph_search.py` of 2026-12-14 has PL9 at 3 bps and PL5 at 2.5 bps as impossible
  under its rules (flat segments only).
- **One rule for all speeds with m moves in a row in 2m + 4 ticks**: only one that starts 4 ticks later can push, and then all moves; the pull of move k comes from one that starts 2k ticks later. So a root needs m partners, and with m odd one chain has all starts (one root), with m even two families (two roots, or a bridge).
  With three or more moves and only one rest (3.75 bps as mmmw, 4 bps as mmmmw) there are no such pushes or pulls at all.
- Plain ladders, one build of 30,000 steps (`trees.py --shapes`; record in the bank): 3.57 bps **PL21** with 18 (19), 3.75 PL26 with 14+14 (22), 3.89 PL30 with 30 (27), 4 bps PL34 with 20+20 (30). At 3.33 bps the same gave PL16, and breeding and long builds then PL14.

## 03:05 to 03:40: what limits the PL?

- **No single segment stands in the way of PL12 at 3.33 bps.** Over all builds here up to PL15, ordinary ladder segments (pushed three times, pulled once, pushing one and pulling one) got down to 10, front ends to 9. The one that is only pulled was never below 14 in 284 cases, but nobody had asked for it: when it counts 2 to 4 blocks more than it weighs (`press.py`, `extra` in the timing), it gets down to **13 and 12**, with the others at 15 and 16
  after short builds (60,000 steps). So the work has to be shared out better; that is not a proof that PL13 exists, all the lightest at once is another matter.
- 3 bps, builds up to PL11: the only-pulled segment got down to 9 (2 of 300), ordinary ones to 7. So no single segment stands in the way of PL9 there.
- 3 bps: long builds of the eight best bred graphs (200,000 steps, 4 each) stay at PL11, five of the 32 with one segment at 11.
- 3.33 bps: 25 minutes of breeding from the PL14 and two others (40,000 steps, 268 builds): nothing lighter than PL15 at these steps.
- 3.57 bps: 195 builds: plain ladder 21 to PL20 with 27 segments.
- `tools/chain_floor.py` crashes with several workers when the memory is nearly full; one question takes more than 30 s then. Not asked yet.

## 03:50 to 04:40: work goes to light segments

`breed.py` hands work from the heaviest segments mostly to light ones now. `round.sh`: one round of breeding and long builds for one speed.

- 3.57 bps: PL20 with two of 28 at 20 (300,000 steps), 2 blocks from the PL19 of the bank (six at 19). Bank: `pl20/ladder_of_28_without_a_loop_357`, no push loop.
- 3.33 bps: of 24 long builds none is PL14, but three have a single segment at 15, and the best has only 7 blocks too many for PL13 (15 14 14 14 14 14 13 ..); the PL14 of the bank has 11.

## 04:40 to 05:35: partners, and graphs by design

- Another round at 3.33 bps (`bred4d`, 24 long builds): no PL14; best one segment at 15, 8 blocks too many for PL13 (7 in the round before).
- **Short builds hardly tell which graph is light in the end.** Over 30 graphs with both, the score of the short builds goes with the middle of the long ones by .33 only (.52 if two blocks may be too many in place of one), and with the blocks above 13 by .05 (.3 if 16 may be). The 30 were chosen by that score, which makes these numbers smaller than they would be for any graph.
- **A segment weighs by its number of partners**, however many moves they make for each other. Long builds: 1 partner 11.7, 2 partners 12.9 (13.7 within two steps of the root), 3 14.1, 4 14.5 (the root 14.8). All bred graphs have one root and 5 to 8 segments with three or more. A root that pushes two is always 15 (9 of 9), one that pushes one 14 or 15.
- `design.py`: random trees of pushes where the missing moves go to whoever has the fewest partners. **Few partners are not enough**: 8 to 12 segments whose ends curl back to pull the root are PL17 to 21 (20,000 steps), as the pulls reach too far. With close pulls and free ends, 14 to 18 segments: PL17 with one at 17, about a plain ladder (85 designs built, all fly).
  They are being bred now (`bred6`): all others come from the same four graphs.

## 06:05: the designed family is lighter than the first one

`bred6` (764 builds of 25,000 steps from 5 designs of `design.py`, then 24 long ones of 250,000): PL15 with one at 15 and **6 blocks too many for PL13** (`best/six_blocks_from_13.flyer`, 19 segments: 15 14 14 14 14 13 ..), after one round. The first family had 7 after three rounds with longer builds and 21 or 22 segments. All five best have one root and five segments with more than two partners (4 4 4 3 3).
So breeding depends much on where it starts: rather several designs and short rounds than one family for long.

## 06:20: 3 bps

- `bred3c` (from the graphs of the PL10 flyers of the bank, with the repaired breeding): PL10 again, 22 segments, 12 blocks too many for PL9 (bank: 13 and 16), and two PL11 with 10.
- `design.py` at 3 bps: 40 designs of 12 to 16 segments, one build of 20,000 steps each: eleven or more are PL11, the best with 13 segments, four at 11. The bred ones from the bank are no lighter with twice the steps. Being bred: `bred3d`.

## 07:00: 3 bps, 7 blocks from PL9

- `bred3d` (from the designs, 25,000 steps, then 24 long builds of 250,000): `best/seven_blocks_from_9_3bps.flyer`, **16 segments: 11 10 10 10 10 10 9 9 9 9 8 8 8 8 8 8**. The PL10 flyers of the bank have 13 and 16. No PL10 among the 24.
- Its shape: a core of six (0 to 5: 10 9 10 11 10 10) that has the only root, one split and the pulls, and a light ladder of ten in front (8 and 9, three at the end 9 to 10). The one at 11 is the root again. No PL10 within two blocks of the root and two more segments (8 sets, proven). For PL9 the core of six has to lose 6 of its 60 blocks.
- 3.33 bps: second round of the designed family (`bred7`): best 8 too many for PL13, not better than 6.
- `fresh.sh`: a family from nothing in one go (designs with their own seed, breeding, long builds).

## 07:30: a cup in place of rounds

- `fam3`, a third family at 3.33 bps: 15 too many for PL13, much worse than the second (6). Second round of the 3 bps family (`bred3e`, 400,000 steps): 8 too many for PL9 with 14 segments, the best stays 7.
- So families differ, and the best five of 45 to 70 designs were chosen after one short build each. `cup.py`: 240 designs begin with 5,000 steps, the best third goes on with three times the steps, and so on; a part of the places goes to children of the best. Judged by the limit at which 6 blocks would be too many.

## 08:00 to 08:15: the cup, and the exact solver on whole backs

- `cup3` (3 bps, 240 new designs, 22 minutes): 8 too many for PL9 with 13 and 14 segments. 1.2 million steps gave 9.52, 3.6 million 9.38 for the best graph (limit at which 6 blocks are too many): **from there on the graph is what counts, not the time.** So all three ways end at 7 or 8. Two at 11 are left as the cup does not look at the heaviest one alone.
- **The solver is fast enough for whole backs at 3 bps** (`exact_layout.py --hard --part --lazy`). `best/seven_blocks_from_9_3bps.flyer`, segments 0 to 5 free: none at PL10 within one block of room (3 s) or two (65 s), both proven. The check: at PL11 it finds another layout of the six without any hint in 9 s.
- `ask_all.py` asks this about all flyers of logs (the too heavy segments and their partners free): 13 flyers one block from PL10, one block of room: all impossible, 2 to 3 s each. With two blocks of room and up to 3 too many: 13 impossible and 2 not answered of the first 15; the rest is being asked.

## 08:40 to 09:00: polishing with the exact solver, and the cup at 3.33 bps

- `cup4` (3.33 bps, designs of 14 to 20 segments, most 14 to 16): PL15 with seven at 15 after 3.6 million steps, far behind `bred6`. The designs with the lowest cost are the small ones, and small is heavy at this speed.
- `ask3b` (3 bps, PL10, two blocks of room, 150 s): of 43 flyers with 1 to 3 blocks too many 15 are impossible and 28 not answered.
- `polish.sh`: `exact_layout.py --rounds`, a few segments free at a time, one block of room, 9 minutes each. 3 bps towards PL9: 7, 8, 8 became 7, 7, 8. 3.33 bps towards PL13: 6 and 11 stay. 3.57 bps towards PL19: 2 and 3 stay. **What the builder ends with is as good as anything near it**, so it is the graph or a very different layout that has to be better.
- Next: designs at 3.57 bps (`fam57`), where only plain ladders were bred so far.

## 10:30: 3.57 bps at PL19 from nothing

- `fam57`: 90 designs of 16 to 26 segments through a cup of 12 minutes, 566 short builds, 24 long ones (250,000 steps). **Two of them PL19**, the record of the bank (`pl19/loop_of_6_and_chains_357`, 6 too many for PL18). 26 segments with 8 too many, 80/80, bank: `pl19/one_pulled_back_357`. From ladders (`bred5` to `bred5c`) it stayed PL20.
- 09:03 to 09:39 were lost to an endless loop in `design.py` (repaired).

## 11:12: 3.57 bps, 3 blocks from PL18

- `fam57b`, the second round (40,000 steps, then 24 long builds of 400,000): seven PL19, the best with three of 25 segments at 19 (`pl19/three_blocks_from_18_357`, 80/80). The record before this day had six at 19. Third round: `fam57c`.
- `family.sh` does all of it for one speed: designs of all sizes, a cup of the designs, breeding, long builds.

## 12:05: what the best graphs have in common (the user asked)

`fam57c`: 1 block from PL18 (24 segments, one at 19). The ten best graphs at 3, 3.33 and 3.57 bps each (relatives of each other at one speed; two unrelated families at 3.33):
- all 30 have **one root** and no loop of pushes, and **exactly one segment with an odd word**, with one move split off from the others: wmmwm, mwmmmw or mmmwmw, wmwmmmm. Also at 3 and 3.57 bps, where nothing has to be bridged (one chain has all starts). It sits right beside the root: it pulls the root in all 30, is pushed by it in 28, and has a second parent in 24. Why it helps there is not known; ladders without one were heavier.
- the root pushes two in 28 of 30, and there is one more split one or two steps on (24 of 30); then ladders.
- three quarters to 95% of all that push somebody are pulled back by it once.
- weight goes by partners (3.57: 15.9, 17.0, 18.6, 18.8, 19.3 for 1 to 5) and by the way from the root (19.5 at the root, 16.6 from 8 steps on): the front has room, the back does not.

## 14:20 to 14:50: designs by hand (the user asked), from what the best ones have in common

- `family_tree.py` draws a flyer as a tree of pushes. The root is the heaviest one in the best at 3 and 3.57 bps (11, 19) and in the best towards PL13 (15): it needs another partner for every move, and pushes two or three.
- **A mutual pair** (`pair.py`): a helper with a gap in its word (01011, 011011, 0111011) moves the root three times as one partner and is pushed by it twice; one third segment pushes all that is left of the helper, at all three speeds. Few partners, and still **much too heavy**: 12.0 against 10.7 (3 bps), 18.0 against 15.0 (3.33), 22.7 against 20.8 (3.57), 12,000 steps each.
  Where another segment pulls the root in place of the helper pushing it, it is up to 3 PL lighter. So pushes in both directions between two segments cost a lot, pulls little: the number of partners alone does not say what a segment weighs.
- **One ladder and leaves** (`leaves.py`): the best graph at 3 bps is one plain ladder with one odd leaf, that pulls the root once and is pushed by the root and one more. Generalised: a ladder covers some moves of the root, leaves the others (one at 3 bps, two at 3.33 and 3.57).
  3 bps: 10 segments, middle of five builds of 36,000 steps 10.80, the best known one with 16 segments 10.67 (`duel.py`). 3.33 bps: 16 segments 16.50, against 15.00. 3.57 bps: 22.75 against 20.83. Ladders in front of the leaves make it heavier.
- `breed.py` made no children at all in 50 minutes at 3.33 bps: like with the long builds it did not know that they can be good. Now it is unsure about that too and tries some. Not raced yet.
- 50 minutes from nothing with the score: 3.33 bps level 14.83 (27 segments, 6 blocks from PL14; the older families 14.8, 14.86 and 14.0), 3.57 bps 19.50 (44 segments; older 18.88). So **not better than the old way yet**.
