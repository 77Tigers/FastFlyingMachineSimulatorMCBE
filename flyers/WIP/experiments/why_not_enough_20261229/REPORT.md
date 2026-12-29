# Why is a graph not enough?

*Night of 2026-12-29. Every test with all its numbers, also the ones that failed: [NOTES.md](NOTES.md).*

You give the builder the graph of a good flyer. It gives you back a flyer that is 1 to 2 PL heavier. The graph is right, a flyer that light exists, so what is missing?

![The PL14 flyer at 3.33 bps and its graph](0_twenty_one.jpg)

## The short answer

1. **Nothing is missing. The graph is enough, if one build gets enough time from an empty world.** A usual build takes 3 seconds and never gets there. With 32 times as many steps (one to two minutes) about half of the builds are as light as the flyer in the bank, and some are lighter.
2. **Knowing more about the good flyer hardly helps**, not even the exact place of every piston. That surprised me: I had predicted the opposite.
3. **A good flyer is one precise lock at the back, with easy chains in front.** Take out a piece of a chain and the builder puts it back every time. Take out a piece of the back and it never does.
4. **Starting anew beats repairing.**

On the way the builder got two improvements, two records fell (<!--REC-->PL26 at 3.89 bps, PL29 at 4 bps), and a mistake in our database came out.

## How to read the numbers

- **Level**: the PL with a fraction, so that "nearly PL13" and "just PL14" are not the same. 13.9 means PL14 where nearly all segments weigh 14, 13.05 means that only few do. Lower is better.
- **Steps**: how often the builder tries to place something. 1 = the usual number, about 3 seconds with 8 threads.
- **±** is the uncertainty by luck. A difference smaller than twice that means nothing.
- **Held-out graphs**: 25 graphs I never tuned on. A change only went into the builder if it did not fail there.

## 1. My prediction, and how it failed

Before the first test I wrote down: *what is missing is not the rough places of the pistons, but who makes which move with which piston, and where that piston sits.*

So I gave the builder hints from the good flyer, each time a bit more.

![Hints](1_hints.png)

On six of the seven graphs it made no difference who makes which move, which kind of piston it is, or where it stands. Only "everything but the glue that connects" gave the flyer back, and then at once.

**A possible explanation.** A piston also needs a side to stand on and a power block, and both should be shared with other pistons. If pistons go in one after the other, 5 to 15% of them end up with another side or power block than in the good flyer. That is enough to lose nearly everything. It is like a lock: with 9 of 10 pins right it is still closed.

**The one exception was worth a lot.** For the ring of 13 the hint helped by 1.8. The builder had chosen the kind of each piston at random out of up to 354 kinds. But in good flyers 1839 of 1844 pistons are of the simplest kind. Now it only takes those at the start: about 1 to 2.6 PL lighter at 2.73 bps and 0.9 on that ring, nothing at 3 or 3.33 bps, where there are only two kinds.

## 2. Take a piece out: what can be put back?

If the whole is too hard, how small must the gap be? I took k segments out of good flyers and let the builder repair them.

![Repairs](4_walls.png)

One segment comes back about half of the time, four hardly ever. And **more time does not help**: these lines are flat. So a gap is not filled slowly, it is filled right at the start or never.

Then I took out every segment once. It is hardly luck: the same gap is filled in 8 of 8 tries, or in 0 of 8.

![Which gaps](3_holes.png)

In the flyer at the top the gaps that are never filled are A, D, E, F, G, H, J and M: the back. The chains always work.

**Why does it fail even if the place of every missing piston is given?** A part of the answer is in the code: for a piston the builder always takes the *cheapest* side and power block of that moment. When the right one costs one block more, it is never tried. <!--WILD-->

## 3. So is it the time?

Repairs do not get better with more steps. New builds do, on all twelve graphs:

![Steps](2_steps.png)

| steps | 1/2 | 2 | 8 | 32 |
|---|---|---|---|---|
| as light as the bank (six graphs) | 0 of 48 | 1 to 2 of 48 | 11 of 48 | about half |

There is no floor in sight. That is the answer to the question of the night: **the graph was enough, the build was too short.** Many short builds do not replace it: 64 builds of half the usual size end 0.2 to 1.8 heavier than one build with all those steps. But from about 8 times the usual size on, four builds of 8 are as good as one of 32.

**Why can a new build do what a repair cannot?** My best explanation, not proven: in a new build the back is still loose while its parts find each other, so all pins can still move. In a repair everything around the gap is fixed, with other pistons in the way, and the gap only fits one key. The old "a heavy flyer has no broken part" ([why_big](../next_step_20261225/why_big/REPORT.md)) says the same from the other side.

<!--ALIKE-->

## 4. What came out of it

**In the builder and on the page:**
- First layouts only use the simplest kinds of pistons.
- A search on a large graph begins with builds of half the usual size, not 1/64. The tiny ones were a waste. On 20 graphs with new seeds 0.24 ± 0.12 lighter for the same time, 10 lighter and 2 heavier.

**Records:** <!--RECORDS-->

![Records](5_records.jpg)

**A repaired database.** 8115 "builds" (6%) were not flyers but guesses of our own estimate, added by mistake. Three graphs at 2.73 bps looked very light because of it. They are out, and the tool refuses them now.

## 5. What did not work

<!--COUNT-->Everything below was measured; most of it over 16 graphs and 6 seeds or more.

| idea | result |
|---|---|
| hints: moves, kinds, places, rough places (errors of 1, 2, 4 blocks) | no gain on 6 of 7 graphs |
| loosen the flyer again halfway and connect it anew | no gain |
| four times as long loose at the start | the loose flyer gets lighter, the end result does not |
| take out a part, work on it alone, then compare ("nested") | 0.06 to 0.24 heavier |
| make power blocks that feed one piston dearer (good flyers share more) | no gain: sharing is a result, not a cause |
| sometimes take a dearer side or power block, in whole builds | -0.06 ± 0.06 |
| break and mend a flyer again and again | far worse than new builds |
| warmer or colder long builds | no gain |
| longer or shorter turns of the 4 builders that share a flyer | shorter looked 0.19 lighter with 5 seeds, 0.03 with 10 new ones |
| nobody waits for the slowest builder | 4 to 13% faster, but 0.19 ± 0.09 heavier |
| share out the moves more strictly in the cheapest way | -0.06 ± 0.09, held-out -0.01 ± 0.10 |

I tried about twenty ideas and two were kept. With so many tries one or two look good by luck; that is why both were tested again with new seeds or graphs. For the first one the held-out result (-0.18 ± 0.15) is not certain over all graphs. I kept it because the gain sits where the reason says it should: at speeds with hundreds of kinds.

## 6. What I do not know

- Where the floor is. The lines still go down at 32 times.
- If "loose while the parts find each other" really is why new builds win. A test would be to melt only the back, slowly, with the chains nailed down.
- Whether graphs with 80 to 150 segments behave the same. The largest one here has 44.
- At 3 and 3.33 bps long builds did not beat the bank. Those graphs have been searched for days, so there the next PL needs a better graph and not a longer build.
