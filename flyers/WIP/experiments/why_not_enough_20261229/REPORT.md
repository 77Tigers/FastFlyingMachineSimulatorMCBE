# Why is a graph not enough?

*Night and morning of 2026-12-29. Every test with all its numbers, also the ones that failed: [NOTES.md](NOTES.md).*

You give the builder the graph of a good flyer. It gives you back a flyer that is 1 to 3 PL heavier. The graph is right, a flyer that light exists, so what is missing?

![The PL14 flyer at 3.33 bps and its graph](0_twenty_one.jpg)

*The PL14 flyer at 3.33 bps. The letters are used below.*

## The short answer

**The back of a record flyer has no spare blocks, and the builder is not precise enough for that.**

- In the flyer above, the nine segments A to I weigh exactly 14 each. That is 126 blocks where 126 are allowed. Backs that the builder makes weigh 128 in total. It misses by two blocks.
- Those nine are all that is missing. Give the builder A to I, nailed down, and it makes the other 12 segments from nothing as light as the record: **8 of 8 times**.
- Without them it ends one PL too high, nearly always: 37 of 38 long builds at PL15, none at PL14. At 3 bps the same: 37 of 38 at PL11, one at PL10.

So at these speeds the graph is enough for a flyer one PL worse. For the last PL, nearly every block of the back has to be right at the same time. On some graphs at other speeds a long build does get there (section 2).

## How to read the numbers

- **Level**: the PL with a fraction. 13.9 means PL14 where nearly all segments weigh 14; 13.05 that only few do. Lower is better.
- **Steps**: how often the builder tries to place something. 1 = the usual number, about 3 seconds with 8 threads.
- **Spare blocks**: how many blocks a segment is below the PL of the flyer.
- **As light again**: the level is not higher than that of the good flyer.
- **±** is the uncertainty by luck. A difference smaller than twice that means little.

## 1. First guess: it does not know who does what (wrong)

Before the first test I wrote down: *what is missing is not the rough places of the pistons, but who makes which move with which piston, and where that piston sits.*

So I gave the builder hints from the good flyer, each time a bit more.

![Hints](1_hints.png)

On six of seven graphs it made no difference who makes which move, which kind of piston it is, or even its exact place. Only "everything but the glue that connects" gave the flyer back, and then at once.

Now I think I know why. With every place known, pistons still go in one after the other, and 5 to 15% end up a block or two off. If there are no spare blocks, that is already too much.

## 2. Second guess: too little time (true for some graphs)

![Steps](2_steps.png)

Longer builds from nothing are lighter. With 32 times the steps, 7 of 24 builds are as light as the bank, all on three graphs (4 bps, 3.57 bps and 2.5 bps). With 128 times the loop of 9 got there too, in one of two builds.

**At 3 and 3.33 bps time does not do it.** From 32 to 128 times nothing much happens. A detour over the graph of another good flyer did not help either.

## 3. Take a piece out: which gaps can be filled?

I took every segment out of seven good flyers, one at a time, and let the builder fill the gap.

![Which gaps](3_holes.png)

It is hardly luck: most gaps are filled every time or never. In the PL14 flyer the ones that are never filled are A, B, C, D, E, F, G and T: the back, and one in the chains. More steps do not help.

## 4. It is always the same place

In the 38 long builds of the PL14 graph, these segments were too heavy: A in 30, C in 29, D in 22, E in 16. The chains nearly never. A is only pulled, by B, C, D and E, so this is one cluster. At 3 bps it is the same design: one segment that is only pulled (too heavy in 30 of 38), and those that pull it.

So I gave the builder a part of the good flyer and let it make the rest from nothing (8 builds each, 8 times the steps):

| given | nailed down? | level in the middle | as light as the good flyer |
|---|---|---|---|
| nothing | | 14.75 | 0 of 24 |
| A to E | yes | 15.75 | 0 of 8 |
| **A to I** | **yes** | **13.90** | **8 of 8** |
| A to I | no | 14.67 | 0 of 8 |
| the other 12 segments | yes | 15.67 | 0 of 8 |

- **A to I are enough.** It works the same way on all five graphs that I tried:

![The hard part given](5_given.png)

With the hard part given, 37 of 40 builds are as light as the good flyer (the other three are 0.03 to 0.06 above it). With the rest given, 0 of 40, and those are even heavier than builds that got nothing: the wrong part is only in the way. "Hard" are the segments whose gaps were rarely filled in section 3, and their neighbours in the first two graphs. I had predicted this for the last three before the test, and was wrong once: in the loop of 5 one easy segment sits between hard ones, and without it 0 of 8 worked.

- **The builder does not keep a good back.** If A to I may move, it is as if they were not given. It starts warm, so that it can get past bad places, and that melts the back. It then does not find it again. Started nearly cold it stays close: 14.00 instead of 14.67, and at 3 bps 10.00 instead of 10.75.
- **It is not the size.** I cut the chains off and let it build only the back. In 12 builds, some with the steps of a very long build, it was never light enough (14.8 at best).
- **It does not overlook these segments.** Telling it beforehand that they are the hard ones made it worse (+0.17 ± 0.10).

## 5. Why those? Because nothing is spare

Over the gaps of all seven flyers, two things go together with success: spare blocks and few partners.

![Spare blocks](6_spare.png)

That could be a coincidence: segments in the back might be hard for another reason and have no spare blocks because of it. So I turned it around. I took the easy gaps, mostly in chains, and took their spare blocks away (the segment counts as that much heavier). Now the PL stays the same in 46% instead of 78%, and gaps without spare blocks in the first place are at 43%.

**What that does and does not say** (corrected in the afternoon). The builder did not get worse: with and without spare blocks it made the segment as light as in the good flyer in the same 72 of 156 cases. Only, a segment with spare blocks may miss that and the PL still stays. So the builder is about as precise everywhere, and in the back you see it. It also means that making the builder care more about such a segment does not make it any more precise.

*(The right picture counts a gap as filled when the PL is as before, the others when the level is.)*

**My explanation.** The builder puts in one piece at a time and takes the cheapest way. That gives a good flyer, not a perfect one: it is off by a block here and there. Chains can take that, as they have blocks to spare. In the back most segments also have three or four partners, so a block that is wrong in one place pushes the next one over the limit.

## 6. Two things that surprised me

**Good flyers of one graph are not alike.** Builds that are as light as the bank look hardly more like it than heavy ones do (how many neighbouring pistons stand the same way: loop of 5 0.33 and 0.33, loop of 6 0.37 and 0.29, 23 segments 0.20 and 0.11). So there are several solutions, not one. How many there are for the PL14 back I do not know.

**Many short builds do not replace a long one.** 64 builds of half the usual size end 0.2 to 2 PL heavier than one build with all those steps. From 8 times the usual size on, one long or several shorter ones are about the same.

## 7. What it means for finding lighter flyers

- For PL13 at 3.33 bps, look for a graph that **has blocks to spare in its back**, not for a longer build. Few partners per segment is a good sign: in our database of about 14,000 built graphs at four speeds, graphs of the same size are heavier the more segments have four or more partners (correlation +0.39 to +0.66). But **that is no new way to choose graphs**: a good part of it is that they have more arrows, and at 3.33 bps our estimate already knows nearly all of it. Whether spare blocks *in the back* can be predicted from the graph is still to be tested.
- Work on the back only. The chains come by themselves, once the back is there and nailed down.
- A builder for the last PL has to change several segments of the back at the same moment. Tonight's attempts at that failed (section 8), so it needs another method, such as an exact solver for those nine segments.

How far is PL13? Our database has 46 different graphs with a PL14 flyer at 3.33 bps. The best flyers of 24 of them are **exactly 7 blocks too heavy** for PL13, and none is closer. That looks like a wall that belongs to this kind of back, not like bad luck. Many of these graphs come from each other, so they are not 24 independent tries.

I have not found a lighter flyer with this yet.

**Now in the builder and on the page:**
- First layouts only use the simplest kinds of pistons: good flyers do that for 1839 of 1844. Held-out graphs -0.18 ± 0.15 over all, 1.5 to 2.6 lighter at 2.73 bps, nothing at 3 and 3.33.
- A search on a large graph begins with builds of half the usual size, as smaller ones were a waste: -0.24 ± 0.12, 10 graphs lighter and 2 heavier.
- If a third or more of a known flyer is missing, the new pistons are laid out all at once around the rest, not one by one: 1.8 lighter with 8 segments out.

**A repaired database.** 8115 "builds" (6%) were guesses of our own estimate, added by mistake. They are out, and the tool refuses them now.

**A side track.** Long builds also lowered ten push limits from 3.89 bps up ([notes 22](NOTES.md)). That took about two hours and was not the question.

## 8. What did not work

| idea | result |
|---|---|
| hints: moves, kinds, places, rough places (errors of 1, 2, 4 blocks) | no gain on 6 of 7 graphs |
| tell it which segments are hard | 0.06 to 0.5 heavier |
| go over a neighbour graph and back | the same as staying |
| loosen the flyer again halfway and connect it anew | no gain |
| four times as long loose at the start | the loose flyer gets lighter, the end result does not |
| take out a part, work on it alone, then compare | mostly heavier, up to 0.24 |
| make power blocks that feed one piston dearer (good flyers share more) | no gain |
| sometimes take a dearer side or power block | -0.06 ± 0.06 |
| break and mend a flyer again and again | on 6 of 7 graphs worse than long new builds |
| warmer or colder long builds | no gain |
| start colder when going on from a flyer | -0.09 ± 0.04, with new flyers -0.06 ± 0.03, with 4 times the steps -0.10 ± 0.06: small but steady. Not for small flyers (+0.03 ± 0.05), so not built in yet |
| other turns for the 4 builders that share a flyer | 0.19 lighter with 5 seeds, 0.03 with 10 new ones |
| nobody waits for the slowest builder | 4 to 13% faster, but 0.19 ± 0.09 heavier |
| share out the moves more strictly in the cheapest way | -0.06 ± 0.09, held-out -0.01 ± 0.10 |

About 25 ideas, three kept. With so many tries some look good by luck, so the second one was tested again with new seeds and the first on graphs that I never tuned on. The first is not certain over all graphs; I kept it because the gain sits where the reason says it should.

## 9. What I do not know

- Why longer builds do find the back at 3.57 bps and up, but not at 3 and 3.33 bps.
- The 2.5 bps flyer has hardly any spare blocks (10 over 23 segments) and most of its gaps are still easy. Its segments have few pistons, so maybe there is less to get wrong. The second graph at 3 bps does not follow the rule well either.
- Why T, in a chain, cannot be filled. Not even with every place known.
- Whether graphs with 80 to 150 segments behave the same.
