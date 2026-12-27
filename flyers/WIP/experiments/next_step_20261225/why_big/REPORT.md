# Why don't big changes help?

*2026-12-27. Data: about 13,000 tries on three graphs. Predictions were written down before each test ([NOTES.md](../NOTES.md), "Why don't big changes help?").*

## The short answer

1. **My first answer was partly wrong.** Big changes looked useless because I repaired them quickly and without heat. With heat and enough time a big change ends about as light as no change at all. So it does no harm in the end, **but it gains nothing either**.
2. **A big change first makes a debt.** Pistons that go back in one by one get bad places. Paying that back takes about as long as a new build, and by then the flyer has forgotten what it was.
3. **A heavy flyer has no broken part.** Its parts fit each other, only the whole fits badly. Nail the rest down and rebuild one part: it does not get lighter. The more of the flyer may move along, the more it gains.
4. **What helps is that everything moves a little, slowly and warm.** Not one part a lot.

It is like a badly packed suitcase, where no single shirt is the problem. This picture passed every test that could have broken it, but see "What I don't know".

## How to read the pictures

- **Weight** is a finer PL: all segments one block lighter = 1 less. Down is better.
- **Made anew**: some neighbouring segments come out and go back in. Then come many *placements* (one placement = the builder tries one change).
- **Heat**: how much heavier a change may make the flyer and still be taken. It cools to 0 during the repair.
- The flyers are ordinary finished builds, **all** of them, not only the heaviest. If you only take the heaviest, they look better the second time by luck alone.

| graph | segments | flyers |
| --- | --- | --- |
| N4 core (the part with the loops) | 9 | 24 |
| N3 | 13 | 24 |
| N4, the whole flyer | 20 | 16 |

## 1. Is it the size of the change, or the repair?

![size](1_size.png)

Without heat (dark blue), 1 or 2 segments anew do nothing and more makes the flyer much heavier. With heat most of that is gone in the two smaller graphs. In no graph is a big change clearly better than only heating (the points at 0).

## 2. The debt

![debt](2_debt.png)

The more is made anew, the heavier the flyer is at first. With more time the lines come together. The large flyer is not there after 120,000 placements if all of it is made anew (+0.76 ± 0.37), with half of it nearly (+0.08 ± 0.24, and -0.32 ± 0.10 with nothing anew).

## 3. Are heavy flyers stuck in a deep hole?

![memory](3_memory.png)

No. Without heat a heavy flyer stays heavy. With heat it forgets that bit by bit, and there is no heat at which it suddenly gets free. Nothing has to be taken out for that.

## 4. How much has to move along?

![loose](4_loose.png)

This is the test that could have killed the suitcase. If the fault were local, loosening the direct neighbours would give the full gain. It gives a tenth to a third of it. In all three graphs the gain grows until everything may move.

This also answers whether moving joints is a cause or a side effect: here I decided how many may move.

## 5. Many small faults, or one thing that hangs together?

![turns](5_turns.png)

Test 4 has a second explanation: many small faults that have nothing to do with each other. Then loosening small parts in turns should work as well. It does not: with everything loose the same flyers end 0.30 ± 0.09 lighter than with small parts in turns, and 0.16 ± 0.06 lighter than with larger ones. One slow cooling is perhaps a bit better than eight quicker ones (0.11 ± 0.08, not certain). With only 16,000 placements in all it was certain: -0.30 for one slow cooling, +0.01 for eight quick ones.

## 6. Is there one bad part?

![parts](6_parts.png)

Hardly. The best part of a flyer in one try gained 0.82, but in the other tries the same part gained only 0.08: nearly all luck. A weak effect is real: in the heaviest quarter that part gains 0.16 ± 0.05 more than any other. That is a quarter of the luck of a single try.

## 7. What does a flyer do when it gets lighter?

![joints](7_joints.png)

At heat 0.2 about 7 of the 13 joints move more than one block, though nothing was taken out. The size of a change is therefore not a fixed number: among the flyers that got at least 0.3 lighter it was in the middle 3 joints at heat 0.05, 4 at 0.1, 8 at 0.2 and 10 at 0.4. At low heat the flyers that moved more also gained more (r = -0.37 ± 0.12), at high heat not.

## Explanations, and what speaks for them

| explanation | what it predicted | what came out |
| --- | --- | --- |
| **Suitcase**: the parts hold each other in place | gain grows with what may move; turns are worse; memory fades slowly | all three |
| One bad region | one part repeats, neighbours are enough | only a weak trace |
| Bad frame: the large outline is wrong, and only a new build helps | memory stays until nearly everything is new | no, heat alone wipes it out |
| Only the time counts | a big change = a new build with as much time | about right for the end result in the small graphs |

My explanation: every segment lies where its neighbours leave room for it. To make a place better, the neighbours have to give way, and theirs too. Heat lets them all give way a little at the same time. A big rebuild puts the new part into the hole that the old one left, so it cannot come out better, or it breaks the surroundings too and then you are building anew.

## What I don't know

- **PL hardly changed in the larger graphs.** The weight fell, but the PL of the flyer at the end did not: N3 +0.04 ± 0.08, N4 with 20 segments 0.00 ± 0.20 (their best settings with nothing anew). In the core it fell by 0.50 ± 0.17 with 64,000 placements. I look at the last flyer here, not at the lightest one on the way as the builder does, so this is too strict, but the weight alone is no record.
- Turns, bad parts and joints were only tested on the core.
- My "all anew" is a bad way to begin in large flyers. The real builder starts from loose points there. So this says nothing against new builds of large graphs.
- Some tries never got whole again and are not in the pictures: with everything anew 10 of 48 (core), 21 of 48 (N3), 7 of 16 (N4). With up to half anew at most 2 of 48, or 1 of 16.
- The first runs with the rest nailed down wasted some placements on changes that were not allowed. Picture 4 is from new runs without that flaw. The old ones point the same way and are in the data.
- Single builders of small to medium size; not tested with crews of 8.

## What could follow for the builder

1. **No squeezer for big rebuilds.** That idea can go.
2. **Slow cooling** seems to be worth more than many short ones. To test with the real builder: one long build against several short ones, with the same time in all.
3. **A move that shifts everything a little**, for example: make room at one place by pushing all neighbours away one block, and let that go on through the flyer. That is what heat does now by luck, one piston at a time. It is the only idea here that could make the builder *much* faster, and it is not tested.

*Again: [again.py](../again.py), [near.py](../near.py), [turns.py](../turns.py), [parts.py](../parts.py), [joints.py](../joints.py); pictures: [why_big.py](../why_big.py). The tries are in `out/again_*` (not in git). The test builder is a patch in `out/test_builder.patch`.*
