# Weird timings above 3 bps

Report for Ruben, 1 January 2027. The question: is there a timing above 3 bps that is so light that PL12 comes within reach?

## The short answer

1. **The best timing is 4 moves in 13 ticks, 3.08 bps.** It was applied the same day: **PL14 with 11 segments** (the record there was PL15). At 3.33 bps PL14 took 21 segments.
2. **An extra piston every second cycle (N3.5) works, but it is heavy**: PL21 at 3.18 bps, 80 of 80 cases. The same goes for the other mixtures that were tried.
3. **The PL can be predicted from the moves and the cycle**: count the pistons n of the longest run of moves. A repeating pattern needs about 2.6 PL per piston if the rhythm is regular and about 3.6 if it is not. The records of whole flyers lie on **4n − 2**.
4. **No timing above 3 bps that I measured gets below PL10, even as an endless pattern without a back or a front.** A whole flyer is 4 above that so far. PL12 above 3 bps is not ruled out, but no timing makes it easy: it needs whole flyers with half of today's extra weight.

![The new record at 3.08 bps](pl14_308.jpg)

## Why three pistons are not enough, and four are

A piston that fires stands still for 4 ticks. It also goes along with every move of its segment, 2 ticks each. So with m moves in c ticks one piston has time for (c − 2m) / 4 shots, and the moves have to come in runs with a rest of 4 ticks after each. A piston can make only one move of a run.

So the longest run decides how many pistons a segment needs. Above 3 bps that is always 4 or more. Of the timings up to 38 ticks, these can do with 4:

| moves in ticks | bps | runs | what it is |
| --- | --- | --- | --- |
| 4 in 13 | 3.08 | 4 | N4 with one tick more rest |
| 10 in 32 | 3.12 | 4 3 3 | an extra piston every 3rd cycle of N3 |
| 7 in 22 | 3.18 | 4 3 | an extra every 2nd cycle, N3.5 |
| 11 in 34 | 3.24 | 4 4 3 | an extra in 2 of 3 cycles |
| 4 in 12 | 3.33 | 4 | N4 |

(7 in 23, 8 in 25, 8 in 26 and a few more are these with spare ticks.) An extra every 5th cycle and the like are mixtures of the same two runs.

## How the timings were compared

- **Middle**: 8 segments in a row, where the first two and the last two are moved from outside. So there is no back and no front. The builder chooses freely who moves whom, up to 3 segments away. Whatever shape is cheapest may come out.
- **Smallest back**: one segment that can only be pulled, by helpers that cost nothing, and that has to push the next one.
- **Whole flyers**: the builder gets nothing but start times and the same computer time for every timing.

About 155 rhythms at 70 different speeds were measured like this, and the simplest ones were compared with an exact search (4, 7, 10 and 13 for N2 to N5). The builds are 0 to 1 above that.

## Finding 1: the number of pistons is not what counts, the rhythm is

![Rhythms with four pistons](chart_rhythms.png)

All of these have four pistons per segment. The endless pattern goes from PL10 to PL48.

- **Regular** rhythms, one run and one rest over and over, are the light ones.
- **Mixed** ones (N3.5 and its family) are 3 to 7 PL heavier at the same number of pistons: N3.5 13, an extra every third cycle 15, in two of three 17.
- **Rests that are too short for a shot** are mostly terrible. Two exceptions: mmwmmw (11, against 10 for N4), and 4 in 13 as 3 + 1 (10).
- **Spare ticks cost nothing and bring nothing** in a middle: 4 moves in 12, 13, 14 or 15 ticks are all at PL10.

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

For whole flyers: **PL = 4n − 2** with n moves in 2n + 4 ticks. In terms of the speed v that is 8v / (5 − v) − 2. All records up to n = 13 are within 2 of it, those for n = 1 to 7 within 1. Beyond that, loops of many segments get below it. Speeds in between do not get a fraction: they pay for the next whole n. That is why PL12 is hard: PL10 is n = 3, which ends at 3 bps exactly, and n = 4 says 14.

For middles there were three versions, each written down before its test:

| version | says | tested on speeds it had not seen |
| --- | --- | --- |
| 1 | 3 per piston − 2, and 2 more for a mixture | 47 speeds: 27 within 1, 37 within 2. Then 11 complicated ones: much too low (4 off on average) |
| 2 | the longest run, and extra for runs and for rests that differ | the same 11: 2.3 off on average, 4 within 2 |
| **3** | **2.56 per piston if regular, 3.6 if mixed** | **10 more: 1.0 off on average, 7 within 1, 8 within 2** |

Version 3 is the simplest and the best. For regular rhythms it is hardly ever wrong: 7 moves in 18 ticks: said 17.9, measured 18; 8 in 20: 20.5 and 20; 9 in 22: 23.0 and 23. What it misses are mixtures (7 in 27: said 10.8, measured 14). Two notes: version 3 knew the results of the first two tests, and an eleventh speed (9 in 31) could not be measured, as planning took too long.

The tool: `python tools/predict_pl.py 4/13 7/22`, or `--grid 34 3 3.4` for every speed between 3 and 3.4 bps.

![Predicted and measured](chart_predicted.png)

## Your ideas, one by one

| idea | what came of it |
| --- | --- |
| an extra piston every second cycle (N3.5) | works, PL21, too heavy |
| every 3rd, or 2 of 3 cycles | heavier still: 15 and 17 in the middle, against 13 |
| every 5th | not built: it is the same two runs in a longer cycle, and longer cycles only got heavier |
| sums of fractions, nice fractions | half right: what counts is that the cycle is one run and one rest |
| the number of pistons may not matter if they are rarely used and share | not seen: four pistons gave PL10 to PL48, but fewer shots per piston did not make any rhythm lighter |
| a segment that carries extras for two others | the builder does this by itself: in the N3.5 flyer F and J each pull three others |
| funky shapes instead of chains | the builder was free to choose who moves whom, so the middles are not plain chains. It did not get them below 10 |
| larger push limits | the same law holds up to n = 13, PL50; from n = 14 on loops do better than it |
| predict the PL from the cycle and the moves | yes, see finding 3 |

## The ranking, for PL12 above 3 bps

| | timing | middle | whole now | verdict |
| --- | --- | --- | --- | --- |
| 1 | **4 in 13, 3.08 bps** | 10 | PL14, 8 blocks too many for PL13 | the best bet: as light as N4 in the middle, lighter at the back, and hardly searched yet |
| 2 | 4 in 12, 3.33 bps | 10 | PL14 | searched for weeks; the back has nothing to spare |
| 3 | mmwmmw, 3.33 bps | 11 | PL16 | 1 heavier everywhere |
| 4 | 7 in 22, 3.18 bps (N3.5) | 13 | PL21 | works, but heavier than N4 although it is slower |
| 5 | 10 in 32, 3.12 bps; 11 in 34, 3.24 bps | 15, 17 | - | the more the cycles differ, the worse |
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

## What went wrong on the way

- **For some hours N3.5 looked like PL12.** Segments that are moved from outside could push others along, and nobody counted that. With that closed it is 13 in the middle. All numbers here are from after the repair.
- **I told you that a back alone and a front alone are at PL12 at 3.33 bps. That was wrong**: what stood in for the front had been put behind and pushed.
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
