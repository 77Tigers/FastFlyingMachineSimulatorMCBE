# Graph constructor: plan

**Goal:** carry graph in, working flyer out, fully automatic. Any graph that has a timing should build.

**PL target:** first any PL. try to get as close as possible to the best-known PL for the graph, or the predicted value. focus on bringing down bigger gaps of >5 first.

## Rules

1. **Speed:** time to construct < time to estimate the PL + 1 s, for every test graph, on the same machine.
2. **Never fails:** if the graph has a timing, a flyer comes out.
3. **Always valid:** a layout that breaks the tables is never kept, not even for a moment.
4. **Same graph, same flyer:** no randomness, and the work is limited by counted steps, not by the clock. The step limit is set so that rule 1 holds.
5. **The simulator has the last word.** If it disagrees with the tables, fix the tables; never work around it.
6. **No special cases** for one graph or one flyer.
7. **Everything earns its place:** a squeezer that can be switched off without making the constructor score worse is deleted.
8. **The estimate goes down on proof, up on a reason.** A lighter flyer proves it too high. A failed or heavy build alone never raises it; that needs a clear geometric reason. Note: humans typically out-do AIs and computers at the wiring of flyers by far (this project aims to close the gap, but just keep it in mind when claiming impossibility).

## Input and output

- **In:** the graph, plus a timing from `tools/src/construct/schedule.rs` (Rust since 2026-12-20, `viewer/graph/timing.js` before that): when each segment moves, and when each piston fires and who carries it.
- **Out:** a `.flyer`, its PL, and per segment the glue, redstone, power, pistons and connecting glue, so it can be compared with the estimate part by part.
- **Code:** Rust in `tools/`, like the simulator, so it can run on the website later.

## Key idea: remove time

Everything moves only along x, so every block keeps its (y, z) forever. The timing says how far apart any two segments or pistons are at every tick. So once per pair, work out the **forbidden x offsets**: where two blocks would

- overlap or run into each other,
- stick together (same material, or glue on the other's redstone),
- carry a piston at the wrong time,
- power a piston at the wrong time.

Building is then packing a still 3D puzzle, and checking a block is a table lookup. When the order within a tick is random, every order must be fine.

Only two rules need the whole segment: it is **connected** (a redstone block or observer joins nothing), and its **load** is the heaviest push it ever takes, riding pistons included.

## Starter: ugly, but always works

- Each piston gets its own **spot**, far from the others: the piston, the glue that carries it, the block it pushes or pulls, and its power.
- Each segment gets its own flat **sheet**, far apart in x, with rods along x to its pistons.
- Rods pass other sheets through holes. Nothing moves sideways, so a hole stays a hole.

The only way to fail is a piston whose timing has no working spot even on its own. That is a timing bug: `schedule.rs` must stop offering it.

Note: you can explore alternatives if it helps! this is just a starter! could even propose a bunch and then pick your favourite dynamically. feel free to add some complexity to the starter.

## Constructor loop

```
flyer = starter(graph, timing)
repeat until no squeezer helps:
    new = squeezer(flyer)
    if new is valid and lighter: flyer = new
```

- **Lighter:** lower heaviest segment, then second heaviest, and so on. Ties: less glue.
- **Squeezers are the only plugins:** flyer in, changed flyer out. The core alone decides what is valid and what is kept.
- **First squeezer:** take one piston out with its glue, put it back in the best spot, reconnect.

## Work loop

```
1. PROPOSE    add a few graphs with a good estimated PL
2. CONSTRUCT  build every test graph: bank + all proposals so far
3. COMPARE    built, estimate and best known PL, part by part
4. FIX        the most common cause of the gaps, and only that one
5. CHECK      rebuild everything; keep the fix only if its score improves and no rule breaks
```

**Construct.** Bank graphs are built twice: with the real flyer's own timing, and with the one from `schedule.rs`. If the first fails, the constructor is wrong. If only the second fails, look at `schedule.rs` first. (Testing only: the constructor itself just gets a graph and a timing.)

**Propose.** The first round uses only the bank, where a flyer is known to exist. After that, a few new graphs per round, mostly with 3-5 segments, since the bank has few of those:

- **Best estimates,** from `tools/graph_search.py`: where the estimate is most likely too low, and where the next record would be.
- **Bank relatives:** a bank graph with one arrow changed, so there is a real flyer to compare with.

Test on a wide range of flyers. Every proposal stays in the test set, with its best PL so far. Focus on N2-5, and PL under 25.

**Fix.** The numbers say what to fix:

| Result | Fix |
|---|---|
| No flyer, or it doesn't fly | Constructor tables, or the timing |
| Built lighter than the estimate | Predictor |
| Built heavier than a known flyer | Constructor |
| Heavier than the estimate, no known flyer | Constructor; if one try doesn't help, accept the gap and write down why in one line |

Accepted gaps are looked at again after every big improvement. Keep a few bank graphs aside and check them only now and then, to notice overfitting.

**Score.** Lower is better, and big gaps count most:

- **Constructor:** sum of (built PL - target)² over the test graphs; a build under its target counts 0. The target is the best known PL, or the estimate if there is none. Targets stay fixed while judging a constructor fix.
- **Predictor:** sum of (best known PL - estimate)², only over graphs with a known flyer. Our own build counts as one only when it is lighter than the estimate.

## Order

1. **Tables.** They must accept the bank flyers and reject broken copies of them.
2. **Starter.** Must fly on every bank graph with 2-5 segments, then the whole bank. (The search picks a timing that doesn't work for at least one of them, `two_body_3bps`; fix that first.)
3. **Squeezer and work loop.** Close the gaps to the PL target above, biggest first. Beating it is a bonus! The goal is accurate predictions and constructions: prediction ≤ best possible PL ≤ built, with the prediction slightly too low but still close.

## Might go wrong

- **The starter's guarantee is not tested yet.** Step 2 tests it.
- **Squeezing gets stuck** far from the best, since it starts so spread out. Then add a second, tighter starter and keep the lighter result.
- **Connecting glue** decides the PL when segments wind through each other (two-body flyer: 14 blocks needed, 33 in the end). That is why a piston is always placed together with its connections.
- **The cheapest timing may build badly.** Then try the best few timings and keep the lightest flyer.
