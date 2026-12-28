# What keeps the builder stuck, and what gets it out?

*2026-12-27. The report after [Why don't big changes help?](../../next_step_20261225/why_big/REPORT.md). Nearly everything is made by one builder on one flyer, on up to 7 graphs; section 8 has the real one. I wrote down what I expected before most tests ([NOTES.md](../NOTES.md)); where I was wrong it says so here.*

## The short answer

1. **Flat or a local minimum? Both: a cage with a flat floor.** 1 in 10 changes is free, but segments only rattle and get nowhere.
2. **Your theory of small global faults is right for chains and mostly wrong for loops.** In chains they are nearly all that is wrong. We now know what they are, and can take many of them out. In loops I made such a fault by hand, and with a little heat the flyer simply gets used to it.
3. **The best heat depends on the graph, but how you cool hardly matters.** No clever schedule beat a plain one.
4. **Passing faults on forwards works at N3.** At N4 I can't tell yet.
5. **One PL less needs only 2 to 5 pistons**, not a rebuild. They are just very hard to find.
6. **The large outline of a flyer is decided at the start**, and heat hardly changes it. Those are the "basins" you asked about.
7. **Eigenvectors, a random direction and a moving hot zone gave nothing.**

## Words

- **Weight**: a finer PL. All segments one block lighter = 1 less.
- **Level**: PL minus 1 / (number of segments at the PL). Closer to what we want than weight.
- **Heat**: how much heavier a change may make the flyer and still be taken. **Cold** = heat 0.
- **Placement**: the builder tries one piston somewhere.
- **±** is the standard error. Less than 2 of them means: could be luck.
- **Core**: the 9 segments with the loops of an N4 graph.

## 1. Flat region or local minimum?

![cage](1_cage.png)

Finished flyers went on without heat. 9 to 11% of the tries are taken and cost nothing. Yet after 40,000 placements a segment is only a quarter of a block from where it was, and it moves less and less. The weight falls by 0.12 to 0.19.

So it is a local minimum, but a flat one with a lot of room for pistons and very little for segments. Heat makes the cage larger. That fits your picture.

## 2. Are small global position faults to blame?

**Test A: make one by hand.** I moved half of a flyer 2 blocks and repaired the seam.

![fault](2_fault.png)

Cold, that costs a lot. With heat 0.1 most of it is gone after 16,000 placements (left: 0.15 ± 0.16, 0.10 ± 0.05 and 0.14 ± 0.09 above the same flyers without a fault). And the halves often did **not** go back: they were still about 1 block off. So a loop has many positions that are about as good. A little damage may stay, as all three numbers are above 0, but it is small.

Purple is important: only taking the joints out and in again does about as much damage in the two N4 graphs. **Good joints are precious, not good positions.**

**Test B: give the builder a move that shifts a group by one block.** This was idea 3 of the last report, the one you liked most.

![stiff](3_stiff.png)

It does not help: nothing at heat 0 and 0.1, and worse at 0.2. Of the forced shifts only 0 to 2.5% ended lighter, as many as without any shift. A shift has to break at least two joints in a loop, and that costs more than the better position brings.

**Eigenvectors** (arrows as springs, the slowest vectors say what moves together) are cheap, but the groups they pick are no better than connected groups picked by chance. My explanation: a joint is no spring. It fits, or it does not.

## 3. Why are long chains so heavy?

Here your theory is right.

![chain](7_chain.png)

The builder **does** find the best pattern, again and again. But the stretches do not lie in one line, and at every seam there is a kink that costs 1 or 2 blocks. N4 looks the same: straight segments weigh the best possible 10 in 80% of the cases, those between two kinks never.

**What is a kink?** This is my favourite picture. The best pattern can point in 4 directions. Colour is the direction:

![walls](10_walls.png)

Every stretch chose its own direction, and a kink is the **wall** between two of them. After a very long run nearly nothing else is wrong: 404 of the 410 segments that weigh 8 have exactly the best pattern, and 26 of the 39 walls that are left are a quarter turn.

That explains why they are so stubborn. A wall costs the same wherever it is, so nothing pulls it anywhere. And it can't be repaired where it is: everything on one side has to turn, or the wall has to walk to an end. That is what you said: the only way to get rid of it is to pass it on.

![pass on](8_pass_on.png)

- **A move that shifts everything in front by one block** (test B) does work here, because in a chain it breaks only one joint: 5.2 ± 0.9 blocks fewer than the usual changes at N3 (230,000 placements), 3.0 ± 0.9 at N4 (57,600).
- **Passing on in one direction**: I made blocks cheaper at one end, so that faults drift there. To the front helps at N3 (another 2.4 ± 0.7 fewer), to the back hurts. At N4 it did nothing in the short run, and in the long one the error is too large (3.8 ± 4.0 fewer).
- **Turning everything in front** should have been the perfect move after that picture. In the short run it was hardly better than shifts (6.2 ± 0.5 against 6.9 ± 0.6 blocks after 230,000 placements). I think the wall segment itself then still has to be built anew, and my move does not do that. **With four times the time it does work**: 1.8 ± 0.5 blocks are left, against 4.0 with shifts alone (920,000 placements, 8 chains each), and with a slope to the front 2.6 ± 0.7 against 3.0 ± 0.5, which is no clear difference.
- **A hot zone that moves along the chain** did not help in any direction, though I expected it to.

**4 of those 16 chains with turns have no wall left at all**: every segment that counts weighs 8. With shifts alone this never happened (0 of 24). At N4, after 230,000 placements, it is 1 of 16, and most chains there are still far from it (8.8 and 11.9 blocks too many). Nothing is copied here, so it cannot make all flyers alike.

## 4. What is the best cooling?

![heat](4_heat.png)

Every graph has its own best steady heat: 0.1, 0.05 and 0.02 to 0.05. In all three it is the heat at which the hot flyer is just a little heavier than the finished one. So yes, it is a function of the graph, and the flyer can tell it itself.

![cooling](5_cooling.png)

But using that brings nothing. "By itself" follows exactly that rule, and it is no better than a straight line from 0.1 or 0.2 to 0. On the way down every schedule passes the good heat anyway. Only beginning at 0.5 or at 0.05 is clearly worse. I expected a gain of 0.05 to 0.15 and was wrong.

**A correction of my last report:** I said one slow cooling is better than many short ones. That was with short ones that all went on from the *same* flyer. From *different* starts the lightest of four short ones is 0.13 to 0.15 lighter in level than one long one (2 errors). Section 5 explains why.

In the real builder small graphs begin at 0.5. Less heat there did not help (+0.16 ± 0.23 at 0.2, +0.33 ± 0.19 at 0.1): a build from nothing seems to need it.

## 5. Which basin are we in?

![outline](6_outline.png)

I scrambled flyers with a lot of heat and cooled them again, 4 times each. **They came back with nearly the same outline.** The core has two kinds: *long*, where the chain 3-4-5-6 goes on along the flight, and *wide*, where it turns aside. Long is 0.4 lighter. After 1,500 hot placements none of 48 tries changed its kind, after 10,000 one, after 40,000 six.

After a short scramble, a quarter to half of the differences in weight at the end belong to the start (core, both other N4 graphs). After 40,000 hot placements that is gone, except in one. In the N3 graph nothing does: there all flyers are of one kind.

Long is only lighter in the core. In the other graphs I found no simple rule for which outline is good. I also moved the chain by force into the other outline: that cost more than the new outline gave, so I can't prove that the outline is the *cause*.

**Your random direction in latent space** (84 flyers, 4 directions each): nothing. The lightest of four is 0.06 ± 0.05 lighter with a weak pull, and 0.01 to 0.02 heavier with stronger ones. Even a strong pull brought flyers only half a block that way: the cage is stronger.

## 6. Which changes were needed for a lower PL?

I heated flyers until the PL was one lower, and then let everything go back that could while the PL stayed low.

![needed](9_needed.png)

About two thirds of the pistons lay differently, but in the middle only **2, 4 and 5** were needed (core, N3, N4), mostly in one place. In 13 of 16 cases these changes made the flyer as a whole no lighter: the heaviest segment gives a block away and others get heavier.

**That is why the weight fell last time and the PL did not: they are two different things.** Weight needs everything to fit better, PL needs one good trade.

So does it help to look only at the PL? A steeper price for heavy segments: no difference (84 flyers). Counting only the blocks above the next PL: the PL fell in 31%, 10% and 25% of the tries, against 27%, 6% and 12% with the best heat for the usual price. Better in all three, but it can still be luck.

## 7. Does it help to heat only the bad places?

As good as heating everything, not better. Hot were only the heaviest segments, only the shortest loop through one of them, or as many connected segments picked by chance (64 flyers, 2 tries, 3 heats).

| level gained at heat 0.1 | everything | the heaviest | their loop | by chance |
| --- | --- | --- | --- | --- |
| core | 0.22 | 0.22 | 0.24 | 0.19 |
| N3, 13 segments | 0.08 | 0.06 | 0.07 | 0.04 |
| N4, 20 segments | 0.14 | 0.14 | 0.15 | 0.05 |

(errors 0.02 to 0.05.) So the bad places are the right places, clearly so in the large flyer, but the builder already looks mostly there.

## 8. Does it work in the real builder?

I put the shift into the real builder, once in 33 turns or once in 10. Same number of placements:

| blocks above the best possible | without | 1 in 33 | 1 in 10 |
| --- | --- | --- | --- |
| chains of 24 at N3 | 17.2 ± 1.3 | 13.8 ± 1.4 | **10.2 ± 1.0** |
| chains of 24 at N4 | 24.6 ± 3.0 | 16.8 ± 3.5 | **10.0 ± 3.3** |

| level, against without | 1 in 33 | 1 in 10 |
| --- | --- | --- |
| 18 usual graphs, 12 to 35 segments | +0.06 ± 0.06 | +0.10 ± 0.07 |

**Long chains get much better, usual graphs do not** (rather a bit worse, as the turns are missing elsewhere). I expected that: their chains are short. The move should only come where a long chain is.

One warning about my own tests: they said that a part of the real builder (heavy segments seem heavier the longer they stay the heaviest) does harm. In the real builder it clearly helps (0.60 ± 0.13 in level). The test builder looked for places in another way. So nothing here counts for the real builder before it is tried there.

## All explanations

| explanation | verdict |
| --- | --- |
| Flat region | yes, for pistons |
| Local minimum | yes, for segments, and for the outline |
| Global position faults in loops | no: made by hand, they are paid for with a little heat |
| Global faults in chains | **yes, nearly all of the extra blocks** (more a wrong direction than a wrong place) |
| A bad cooling schedule | no |
| One bad place | for the PL yes (2 to 5 pistons), for the weight no |

## What I don't know

- Slope to the front at N4, and why it should be harder there.
- Chains of 24 are longer than those in our records (4 to 8).
- The PL of those chains is still 10 at N3 and 12 to 13 at N4: one wall that is left is enough. Only the 4 perfect ones at N3 are better.
- What makes an outline good, outside the core.
- In section 2 only flyers count in which all three cases fit (13 of 24, 15 of 24, 7 of 16), in section 6 3 of 19 tries are left out because the way back could not be checked. The needed changes are what my way back found; it may miss smaller ones.
- I looked at many things, so one or two of the results near 2 errors are probably luck.

## What I would do next

1. **Put the shift into the builder, only for long chains.** How often it comes should follow from the graph: how many segments hang on a joint. With it we can finally try middles with several chains at N3 and N4 with the builder.
2. **A better move for walls**: turn everything in front *and* build the wall segment anew. Plain turns get there already, but slowly.
3. **Use the outline**: more, shorter builds from different outlines, and stop early with outlines that do badly. The builder does this a bit already.
4. **A last step for the PL**: only 2 to 5 pistons are needed, so try all of them around the heaviest segment, or ask the exact solver. One quick try with the solver found nothing in 85 seconds.
5. Repeating patterns: you asked me to remind you. **I'd wait with it**, as passing on already does part of the job without copying.

*Again: the scripts in [the folder above](../), one per section; pictures: [pictures.py](../pictures.py). All tries are in `out/*.jsonl` (not in git), the test builder is the branch `test-builder-unstuck`.*
