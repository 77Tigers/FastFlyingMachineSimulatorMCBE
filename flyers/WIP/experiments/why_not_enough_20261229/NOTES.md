# Why is a graph not enough? Notes of the night of 2026-12-29
Plan: [PLAN.md](PLAN.md). What came out as a story: REPORT.md. Everything that was tried is in here, also what failed.

**Prediction, written down before the first test:** what is missing is not the rough places of the pistons, but who makes which move with which piston, and where that piston sits.

**Graphs.** `tune`: 7 of the bank and 9 random ones of the database; `held`: 10 of the bank and 15 random ones, never tuned on ([compare.py](compare.py), [sample.py](sample.py)). All have 10 segments or more, as only those start from a layout of points.
The test builder is the branch `night-hints` (variables in `build/points.rs`).

## 1. What the first layout knows
A build of a large flyer begins with a formula: every piston is a point, and the formula says how heavy the segments get. `hinted` gives it something of the good flyer: `choice` (which piston makes which moves), `spot` (also
what kind of piston it is: how far its block is, and which segments hold it), `place` (also where it is).

What the formula says (middle of 3 layouts, [scores.py](scores.py)):

| graph | own layout | knows the choice | knows the kind | the good flyer itself |
|---|---|---|---|---|
| ring13, PL18 at 3.08 bps | **38.0** | 22.5 (with rule below) | 22.3 | 24.4 |
| nineteen, PL10 at 3 bps | 20.5 | 20.4 | 20.3 | 20.3 |
| twenty-one, PL14 at 3.33 bps | 24.2 | 23.8 | 23.8 | 23.9 |
| loop of 6 and chains, PL19 at 3.57 bps | 28.3 | 28.2 | 28.2 | 27.7 |
| loop of 9 and chain, PL27 at 3.89 bps | 32.8 | 32.7 | 32.7 | 34.6 |
| loop of 5 and chain, PL30 at 4 bps | 34.0 | 33.3 | 33.3 | 34.9 |
| branched 23, PL6 at 2.5 bps | 16.9 | 16.6 | 16.6 | 15.8 |

- **Ring13 is searched badly**: its own layouts score 38, the good flyer 24. The reason: the kind of every piston is drawn at random out of up to 354, and nearly all of those have to be held by three to five other segments. **In good flyers
  every piston is of the simplest kind**: of the 1844 pistons of 17 flyers of the bank 1839 are held by as few segments as possible (nearly always one). A rule "each block that holds it makes a kind so many times less likely" brings the score to 24.6.
- **For the others the formula cannot tell the good flyer from its own layouts**: it gives them the same score. There the first layout is not searched badly, it is judged blindly.

## 2. Simple kinds only: helps where there are many kinds
`SPOT=x`: a kind is x times less likely per block that has to hold it. 16 graphs, 10 seeds, half of the usual steps: -0.035 +- 0.086 over all, but ring13 -0.9 and the graph at 2.73 bps -1.0. Those have hundreds of kinds per piston, the others two.
Only such kinds in the whole build (`FEW`, 3 of 4 turns): no further gain, 4% less time.

## 3. The hints: even with every piston in its place the builder does not get the flyer back
7 graphs of the bank, 8 seeds, half of the usual steps, level in the middle:

| graph | the good flyer | nothing | choice | and kind | and place | place +-1 | place +-2 | place +-4 | only places |
|---|---|---|---|---|---|---|---|---|---|
| ring13 | 17.00 | 19.75 | 18.71 | 18.00 | 18.00 | 18.00 | 17.77 | 18.00 | 20.25 |
| nineteen, 3 bps | 9.94 | 11.25 | 11.00 | 10.90 | 10.89 | 10.93 | 10.94 | 11.50 | 11.25 |
| twenty-one, 3.33 bps | 13.91 | 15.50 | 15.25 | 15.67 | 15.79 | 15.78 | 15.75 | 16.00 | 16.75 |
| loop of 6 and chains | 18.83 | 20.50 | 20.86 | 20.71 | 20.90 | 20.94 | 20.93 | 21.25 | 21.82 |
| loop of 9 and chain | 26.00 | 29.25 | 29.25 | 29.88 | 28.90 | 28.80 | 29.58 | 29.23 | 29.83 |
| loop of 5 and chain | 29.67 | 31.00 | 31.00 | 30.75 | 31.83 | 31.58 | 32.50 | 31.83 | 31.25 |
| branched 23 | 5.94 | 6.71 | 6.79 | 6.83 | 6.67 | 6.67 | 6.80 | 6.78 | 6.75 |

(`settle` chose the kinds again in this table, see 4.) **So the prediction was wrong**, except for ring13. Knowing who makes which move with which piston, and where that piston sits, is worth nothing on six of seven graphs.

## 4. What is worth something: the bones
`bones`: the good flyer without the glue that only connects. Its pistons, the glue that they stand beside and the power are there. Connected again it is the good flyer or nearly so **at once** (without changes to the loose flyer:
17.0, 9.9, 13.9, 19.5, 28.0, 29.7, 5.9), and it stays there. So finding the connections is not the problem; it is easy when the rest is right.
In between ([trace.py](trace.py), 4 seeds, end level): places + sides (the glue beside pistons), places + power, places + both:

| graph | good | nothing | place | + sides | + power | + both | bones |
|---|---|---|---|---|---|---|---|
| ring13 | 17.0 | 19.8 | 17.6 | 18.8 | 18.2 | 17.9 | 17.0 |
| nineteen | 9.9 | 11.2 | 10.9 | 11.0 | 11.2 | 10.8 | 9.9 |
| twenty-one | 13.9 | 15.7 | 15.8 | 15.8 | 15.3 | 15.3 | 13.9 |
| loop of 6 | 18.8 | 20.6 | 21.1 | 21.3 | 20.6 | 21.2 | 19.0 |
| loop of 9 | 26.0 | 29.0 | 29.4 | 30.4 | 28.8 | 29.1 | 26.8 |
| loop of 5 | 29.7 | 31.2 | 31.2 | 31.0 | 30.8 | 30.5 | 29.7 |
| branched | 5.9 | 6.8 | 6.6 | 6.7 | 6.0 | 6.0 | 5.9 |

"Both" is nearly the bones, but put in one after the other in random order 5 to 15% of the pistons end up a block or two off, and that alone loses most of it (settled at 24 instead of 15 on twenty-one). A good flyer is a lock where all pins have to be right.

## 5. Break and repair
Pistons that push, pull or are carried by k segments that hang together are taken out; then it goes on as usual from there (half of the usual steps, 6 seeds, 7 graphs). As light as before again: k = 1: 20 of 42, k = 2: 12, k = 4: 3, k = 8: 0
(when the pistons have to make the same moves again: 20, 9, 3, 1). **With 4 of about 18 segments out it is as heavy as a build from nothing, with 8 it is much heavier** (+1.9): filling a hole piston by piston is worse than a first layout of points.

## 6. Loosen it again: no
Take out the connections in the middle of a build, change the loose flyer, connect it again (`CYCLE`): 4 graphs, 4 seeds, no gain in any round. A loose flyer looks 1 to 2 lighter than it can be, and connecting it costs 4 to 8 at once.
Also no gain: four times the steps for the loose flyer (`LOOSE=4`: its level gets 1 to 3 lower, the end is the same).
