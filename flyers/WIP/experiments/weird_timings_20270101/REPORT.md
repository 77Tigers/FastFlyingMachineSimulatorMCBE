# Weird timings above 3 bps

Report for Ruben, 1 January 2027. The question: is there a timing above 3 bps that is so light that PL12 comes within reach?

**Corrected the same evening.** Most rhythms were first measured with one step between segments only (each begins 4 rt before the next). With other steps many are much lighter, so the first version was too harsh on rhythms with short rests and on mixtures. And the prediction did not work for mmwmmw; now it does. Letters: m is a move (2 rt), w a wait of 2 rt, v one of 1 rt. Ticks are rt.

## The short answer

1. **The best timing is mmmmwwv, 4 moves in 13 rt, 3.08 bps.** It was applied the same day: **PL14 with 11 segments** (the record there was PL15). At 3.33 bps PL14 took 21 segments.
2. **An extra piston every second cycle (N3.5) works, but it is heavy**: PL21 at 3.18 bps, 80 of 80 cases. The same goes for the other mixtures that were tried.
3. **The PL can be predicted.** A whole flyer needs about **1.5 × the PL of its middle, less 1**, whatever the rhythm: mmwmmw has a middle of 11, so 15.5, and the best one is PL16. For the rhythms with long enough rests the middle follows from the moves and the cycle alone: 2.56 PL per piston of the longest run if the rhythm is regular, 3.6 if not.
4. **No timing above 3 bps that I measured gets below PL10, even as an endless pattern without a back or a front.** A whole flyer is 4 above that so far. PL12 above 3 bps is not ruled out, but no timing makes it easy: it needs whole flyers with half of today's extra weight.

![The new record at 3.08 bps](pl14_308.jpg)

## Why three pistons are not enough, and four are

A piston that fires stands still for 4 ticks. It also goes along with every move of its segment, 2 ticks each. So with m moves in c ticks one piston has time for (c − 2m) / 4 shots, and the moves have to come in runs with a rest of 4 ticks after each. A piston can make only one move of a run.

So with long rests the longest run decides how many pistons a segment needs. Above 3 bps that is always 4 or more. With short rests (mmwmmw) a piston stays behind while its segment goes on, and another segment takes it along. The time is enough for that as well: 4 rt for the shot and 2 for each of the other three moves is 10, and there are 12. Speeds up to 34 rt where 4 pistons are enough, with the lightest rhythm found for each:

| moves in rt | bps | lightest rhythm | middle |
| --- | --- | --- | --- |
| 4 in 13 | 3.08 | mmmmwwv, mmmvmww | **10** |
| 10 in 32 | 3.12 | mmmmwwmmmwwmmmww, mmmwmwmmwmwmmwmw and one more | 14 |
| 7 in 22 | 3.18 | mmmmwwmmmww (N3.5), mmmwmwmmwmw | 13 |
| 11 in 34 | 3.24 | mmmmwwmmmmwwmmmww | 13 |
| 4 in 12 | 3.33 | mmmmww | **10** |

## How the timings were compared

- **Middle**: 8 segments in a row, where the first two and the last two are moved from outside. So there is no back and no front. The builder chooses freely who moves whom, up to 3 segments away. Whatever shape is cheapest may come out.
- **Smallest back**: one segment that can only be pulled, by helpers that cost nothing, and that has to push the next one.
- **Whole flyers**: the builder gets nothing but start times and the same computer time for every timing.

About 155 rhythms at 70 different speeds were measured like this, and the simplest ones were compared with an exact search (4, 7, 10 and 13 for N2 to N5). The builds are 0 to 1 above that.

## Finding 1: the number of pistons is not what counts, the rhythm is

![Rhythms with four pistons](chart_rhythms.png)

All of these have four pistons per segment, each at its best step between the segments. The endless pattern goes from PL10 to PL31.

- **Regular** rhythms, one run and one rest over and over, are the lightest, or as light as any other.
- **Mixed** ones (N3.5 and its family) are 3 PL heavier and more: 13 and 14 at best.
- **Short rests are not bad in themselves.** mmmvmww is at 10 too, mmwmmw at 11, mmmwmw at 12, and mmmwmwmmwmw is as light as N3.5. But most of them are at 14 to 31.
- **The step between segments matters a lot**: mmmwmw is at 21 with a step of 4 rt and at 12 with 2. That is what the first version missed.
- **Spare time costs nothing and brings nothing** in a middle: 4 moves in 12, 13, 14 or 15 rt are all at PL10.

Nice fractions are indeed better, but for a simpler reason than the fraction: a cycle that repeats after one run. My explanation, which is not proven: in a mixed rhythm one and the same arrangement of pistons and power has to fit two different situations, as the neighbours are in another phase after a long run than after a short one.

"Many pistons that are rarely used and share" did not help. Mixed rhythms do get pistons that fire twice per cycle, and the builder shares the moves out as 1 + 1 + 1 + ½ by itself. But every piston still has to be carried all the time, and its glue and power have to be there all the time.

## Finding 2: where the weight is

| | N3, 3 bps | 4 in 13, 3.08 bps | N3.5, 3.18 bps | N4, 3.33 bps |
| --- | --- | --- | --- | --- |
| middle | 7 | 10 | 13 | 10 |
| smallest back that pushes all moves of the next | 9 | 7 | 11 | 12 |
| whole flyer, only start times given, equal time | 11.75 | 18.5 | 20.8 | 16.0 |
| best whole flyer there is | PL10 | **PL14** | PL21 | PL14 |

Rows 1, 2 and 4 are push limits; row 3 is the level, where 11.75 means PL12 with a quarter of the last step still to go.

- **A segment that is only pulled and moves nothing needs exactly 2n − 1** (3, 5, 7, 9, 11, 13 for n = 2 to 7; the last three were said beforehand). That is not where the problem is.
- **The back is**: it also has to push the next one. At N4 that is 12 at least in this test, so PL12 at 3.33 bps would need a back without a single block too many.
- **With one tick more the smallest back drops from 12 to 7.** There the free helpers can carry the pistons that push, so a real flyer has to pay some of that elsewhere. It is still the one place where a timing above 3 bps is clearly lighter than N4.
- **Also in real backs of 8 and 10 segments 4 in 13 is lighter, 14 against 17 for N4 (long builds: 14 against 15).** That test is a little unfair to N4: in a chain of full pushes N4 only ever gets every second start time, and 4 in 13 gets them all.
- The third row shows what that is worth without work: 3.08 bps has 13 start times instead of 6 and is slow to plan, so blind building finds good graphs later there. It needs the graph search.

## Finding 3: predicting the PL

![Records](chart_records.png)

For n moves in a row and a rest (mmww, mmmww, ..) the records lie on **4n − 2**, never more than 2 off up to n = 13; from n = 14 on, loops of many segments get below it. But that says nothing about mmwmmw.

![Whole flyers against their middles](chart_middles.png)

**Whole = 1.5 × middle − 1 works for any rhythm.** No banked flyer is more than 1.5 below it, and wherever much work was put in, the record is within 2 of it. The ones far above have been tried once or twice, mostly with two or three segments. So it looks like the place where a rhythm ends after a lot of searching, not where any flyer of it is.

How sure is that: the rule was made from these flyers. Two rhythms were measured after it was written down: mvmvmvmv (29 said, 31 in the bank) and mmmwv (32 said, 35 in the bank). A real test would be a search at mmmwmw: 17 said, 21 in the bank. It does not say that a lighter middle makes a lighter flyer: at mmmmww it is the back that is at 14, while the chains are at 10 already.

For the middle from nothing but the moves and the cycle there were three versions, each written down before its test:

| version | says | tested on speeds it had not seen |
| --- | --- | --- |
| 1 | 3 per piston − 2, and 2 more for a mixture | 47 speeds: 27 within 1, 37 within 2. Then 11 complicated ones: much too low (4 off on average) |
| 2 | the longest run, and extra for runs and for rests that differ | the same 11: 2.3 off on average, 4 within 2 |
| **3** | **2.56 per piston if regular, 3.6 if mixed** | **10 more: 1.0 off on average, 7 within 1, 8 within 2** |

Version 3 is the simplest and the best. For regular rhythms it is hardly ever wrong: 7 moves in 18 ticks: said 17.9, measured 18; 8 in 20: 20.5 and 20; 9 in 22: 23.0 and 23. What it misses are mixtures (7 in 27: said 10.8, measured 14). Two notes: version 3 knew the results of the first two tests, and an eleventh speed (9 in 31) could not be measured, as planning took too long.

The tool: `python tools/predict_pl.py 4/13 7/22`; `--measure mmwmmw` for any rhythm, which has the builder make the middle (under a minute mostly); `--grid 34 3 3.4` for every speed between 3 and 3.4 bps.

![Predicted and measured](chart_predicted.png)

## Your ideas, one by one

| idea | what came of it |
| --- | --- |
| an extra piston every second cycle (N3.5) | works, PL21, too heavy |
| every 3rd, or 2 of 3 cycles | 14 and 13 in the middle, like N3.5 (13) |
| every 5th | not built: the same two runs in a longer cycle |
| sums of fractions, nice fractions | partly: a cycle of one run and one rest is the lightest, but mmmvmww is as light without that |
| the number of pistons may not matter if they are rarely used and share | not seen: four pistons gave PL10 to PL31, but fewer shots per piston did not make any rhythm lighter |
| a segment that carries extras for two others | the builder does this by itself: in the N3.5 flyer F and J each pull three others |
| funky shapes instead of chains | the builder was free to choose who moves whom, so the middles are not plain chains. It did not get them below 10 |
| larger push limits | the same law holds up to n = 13, PL50; from n = 14 on loops do better than it |
| predict the PL from the cycle and the moves | yes, see finding 3 |

## The ranking, for PL12 above 3 bps

| | timing | middle | whole now | verdict |
| --- | --- | --- | --- | --- |
| 1 | **4 in 13, 3.08 bps** | 10 | PL14, 8 blocks too many for PL13 | the best bet: as light as N4 in the middle, lighter at the back, and hardly searched yet |
| 2 | 4 in 12, 3.33 bps | 10 | PL14 | searched for weeks; the back has nothing to spare |
| 3 | mmwmmw, 3.33 bps | 11 | PL16 | 1 heavier in the middle, 2 as a whole |
| 4 | 7 in 22, 3.18 bps (N3.5) | 13 | PL21 | works, but heavier than N4 although it is slower |
| 5 | 11 in 34, 3.24 bps; 10 in 32, 3.12 bps | 13, 14 | - | like N3.5, and nobody has built one |
| 6 | 5 and more pistons | 13 and up | PL19 | never |

## Applied: PL14 at 3.08 bps

The best flyer at 3.08 bps was two blocks away from PL14. `breed.py` changed that graph and got to PL14 (loads 14 eight times, 13 three times) within a minute, and it passes all 80 cases: [eleven_segments_308](../../../bank/pl14/eleven_segments_308.flyer). After that the same search only made the front longer, which does not help the eight segments at 14.

Five other ways did not get below it in the rest of the evening:

| what | result |
| --- | --- |
| 48 minutes of new graphs from everything known, short builds and then long ones | 14.75 at best, in graphs of 10 to 14 segments |
| a search of its own from each of the eight lightest kinds of backs, 10 minutes each | two of them stop at exactly the same place (eight segments at 14), the other six get no lighter |
| new designs of 50 other kinds of backs, then a search inside six of them, 9 minutes or less each | one got from 17.7 to **15.00** in two minutes: 12 segments, a tree without a push loop, whose root is pulled by three others. About 25 minutes more brought nothing lighter |
| the explorer, 15 minutes from two flyers at that place | no change |
| eleven long builds from nothing for the six lightest graphs | 14.75 to 15: **the PL14 flyer was only found by changing a flyer that was there already** |

(Level 14.75 is PL15, with four segments at 15.) So this graph looks to be at its floor for the builder, and PL13 probably needs another back, not more computer time for this one.


The N3.5 flyer with its graph. The arrows with a 6 are three pistons that each fire twice per double cycle; the seventh move is mostly a pull by another segment:

![N3.5](n35.jpg)

## Chains that share power (only begun)

Pieces of 8 segments, the ends moved from outside ([pairs.py](pairs.py); 1 to 3 seeds of 15,000 steps, so each number can still be 1 or 2 too high):

| pushes + pulls | mmmmwwv | mmmvmww |
|---|---|---|
| 4 + 0 | 12 (step 5) | 16 (step 4) |
| 3 + 1 | 11 (step 5) | 11 (step 4) |
| 2 + 2 | 15 (step 5) | 11 (step 4) |
| 1 + 3 | nothing found (step 5) | 15 (step 4) |

- The step between segments matters as much as the mix: 4 pushes at mmmmwwv are PL12 at step 5 and PL16 at step 4.
- Two 2 + 2 chains of mmmvmww side by side, one 1 tick later, with no arrows between them: PL9 instead of 12 (8 segments long). **With 12 segments per chain that is gone: 13 with and without the second chain.** So it may only help near the ends, or the long ones are not built well enough.
- The layout of points that large flyers start from does not know that two pistons can share a power block: it counts every piston's power on its own. Not changed yet.

### How good flyers share power ([sharing.py](sharing.py), 15 flyers of the bank, 1008 pistons)

- 28% of the pistons have a power block alone, 24% share it with one other, **47% are in groups of three or four**. So sharing is not a matter of pairs: the power block has to be a point of its own.
- **45% of the pairs that share move different segments**, and 19% fire at different times.
- They are 2 or 3 blocks apart, nearly always the same x or one further.
- The PL14 flyer at mmmmwwv shares less than most: 1.57 pistons per power block, 1.84 in all.

### Jenga ([jenga.py](jenga.py))

Two segments side by side, each pushes both in front of it twice. 8 layers, ends moved from outside, 50,000 steps, 2 seeds: PL15 at mmmmww and at mmmmwwv, against PL10 for two plain chains. With the two of a layer 2, 4 or 6 ticks apart (15,000 steps) it cannot be built at all (mmmmww) or nothing was found (mmmmwwv).
With as many steps, one plain chain of 8 alone is at PL10 too, so for only pushes the second chain gave nothing.

### Chains next to each other, each 1 tick later ([hubs.py](hubs.py))

mmmvmww, 2 pushes and 2 pulls, 8 segments per chain, 10,000 steps per chain, 6 seeds. The level; 8.83 is PL9.

| chains | start | lightest | middle |
|---|---|---|---|
| 1 | | 11.00 | 11.25 |
| 2 | 0, 1 | 8.83 | 9.78 |
| 2 | 0, 2 | 9.67 | 10.00 |
| 3 | 0, 1, 2 | 8.91 | 9.25 |
| 4 | 0, 0, 0, 0 | 11.80 | 11.94 (two of six found nothing) |
| 4 | 0, 1, 2, 3 | 9.50 | 9.88 (4 seeds, 6,250 steps per chain) |

A chain 4 ticks later is the same chain one segment further, so four chains at 0 to 3 close a ring in which each has a neighbour 1 tick off. That ring is not lighter than two or three chains, though it also got fewer steps per chain.
**A chain that is 1 tick off helps; four chains in step gain nothing.** Two are enough.

### Double pulls (Ruben's rule, checked with all start times)

One segment can pull another at most **1 + slack** times per cycle; slack = cycle - 2 x moves - 4. 3/10, 4/12 and 5/14: once. 3/11 and 4/13: twice. 3/12 and 4/14: three times.
A root that only two segments pull, twice each, needs mmvmmwv at 4/13, and there are 44 choices of start times for it.

### Starting from shared power: tried, not in the builder ([bonds.patch](bonds.patch))

Power blocks as points of their own, pistons put at them on purpose with the distances that fit, those blocks placed first, and no heat in the first rounds.

- The start then shares more (1.5 instead of 1.15 pistons per power block), but the first loose round makes both alike (1.46); two thirds of the bonds are gone. Without heat in the first three rounds it stays at 1.7 to 1.85. In the end both are at 1.7 ([bonds.py](bonds.py)).
- **Which pistons share is not what is wrong**: 50 to 90% of the sharing pairs are in the record flyer as well, with and without bonding, by chance it is 3% ([right.py](right.py)). That 3% counts pairs that could never share too, so real chance is higher.
- 16 graphs, 6 seeds: -0.01 +- 0.14, lighter 8, heavier 7. The lightest of 4 builds when half of them are bonded: +0.02 +- 0.04, lighter 5, heavier 10 ([mix.py](../why_not_enough_20261229/mix.py)). Two chains side by side, 8 seeds: 2 + 2 chains 9.88 in the middle instead of 9.00, 3 + 1 chains 10.25 instead of 10.58.

### New backs at mmmmwwv: [backs_308_20270101](../backs_308_20270101/NOTES.md)

## What went wrong on the way

- **For some hours N3.5 looked like PL12.** Segments that are moved from outside could push others along, and nobody counted that. With that closed it is 13 in the middle. All numbers here are from after the repair.
- **I told you that a back alone and a front alone are at PL12 at 3.33 bps. That was wrong**: what stood in for the front had been put behind and pushed.
- **Most rhythms were measured with one step between segments**, see the top.
- Some rhythms of 28 ticks and more could not be measured: planning took too long or ran out of memory. What takes the time is known now (one search, for pulls that fire once in a long cycle), it is on the list of things to repair. The long mixed ones that were measured may be 1 or 2 too heavy, as their builds were not finished settling.

## What changed in the tools

- Flyers in which a piston fires more than once per cycle are built, read and checked right. Before, `check` rejected them.
- The exact search for endless patterns is up to 20 times faster and can look for the lowest PL itself (`tile --best`).
- Planning at odd cycles is 2 to 3 times faster.
- `breed.py --rhythms`: a search that keeps to the rhythms you name.
- `tools/predict_pl.py`.

## What I would do next

1. **Stay at 4 in 13 ticks, with other backs.** One search soon only knows one kind, so each kind needs its own. 250 kinds have been built at least once, and only about fifteen got a search.
2. **Get the exact solver to work at 13 ticks**: can the first segments of the PL14 flyer be at 13 at all? That says whether PL13 needs another graph or only more building. I tried it today: setting up the question alone took more than 5 minutes for one segment, and then there was no answer.
3. Leave mixtures of cycles alone, unless someone finds an arrangement that does not have to fit both.

All data: `out/` in this folder (on the laptop), how to measure it again: [patch.py](patch.py) (middles), [last.py](last.py) (smallest backs), [free.py](free.py) (whole flyers), [fit3.py](fit3.py) (the formula), [charts.py](charts.py). The predictions as they were written: [PREDICTIONS.md](PREDICTIONS.md).
