# The graph constructor

A carry graph in, a flyer out. The plan behind it is in [GRAPH_CONSTRUCTOR_PLAN.md](GRAPH_CONSTRUCTOR_PLAN.md), the page that uses it in [VIEWER.md](VIEWER.md).

**Graph constructor.** `node tools/graph_build.mjs [--cycle RT] [-o OUT.flyer] "A>B 3" "B<A 1" ..` builds a flyer from a carry graph (`"A-dot1" "C-dot1" "dot1>B 3"`: A or C may bring those),
in about a second for small graphs. It needs `target/release/graph-construct` (build command in [TOOLS.md](TOOLS.md)), which can also
`check FLYER..` the rules on real flyers, say with `read FLYER..` what it could not go on from, and `build --from FLYER [--timing FILE]` to go on from a flyer, also with other words: segments that
still move the same keep their blocks, whatever their names. With `--free` `graph_build.mjs` keeps only when
every segment moves, and `graph-construct build --timing FILE` then picks the arrows. `tools/graph_bench.mjs GRAPHS.json` compares
built, estimated and best known PL, and `--rebuild FLYER..` builds real flyers again from scratch; `tools/graph_explore.mjs SEGMENTS MOVES CYCLE` goes through all graphs where every segment plays the
same part; `tools/graph_evolve.mjs` and `tools/word_evolve.mjs MOVES CYCLE LOG` keep changing graphs or words and build the results (the
last one changes the best flyers so far, `--start FLYER` to begin with one, `--rows` for segments that make all their moves in a row, which is
the lightest from 3 bps on with many segments, `--every` to build every set of words once first, for up to 5 segments).
`tools/word_grow.mjs MOVES CYCLE LOG` grows flyers from a small core instead: new segments in front are free to be heavy at first and take work over
from the others, then they have to become light too. Lines `extra SEGMENT BLOCKS` in a timing file do that: the segment counts that much heavier.
The builder may use any arrow of the graph for a move as long as the numbers add up, and half of its attempts look for symmetric flyers
(`tools/src/construct/build/symmetry.rs`). Any segment that moves at the right time may carry a piston for a part of the cycle, as long as
the one that the arrow starts from is the one that brings it, and where the cycle is long enough a piston stays out for as long as it has power.
Most graphs that have no timing otherwise get one that way. On large flyers up to four of its eight builders (threads, or workers of the page) work on the same flyer, at different places.
From 10 segments on, a new flyer starts from a layout (`tools/src/construct/build/points.rs`): all pistons are points that move to where a formula
expects the lowest PL, and only then come the blocks. If the graph allows it, half of the builders make that layout its own image after half a turn or a quarter turn.
When it goes on from a flyer that lacks a third of the pistons or more, the new ones begin as points too, around those that are there. A new build of the whole flyer often still ends lighter.
**Parts that no arrow connects** are first built alone, each kind once, with half of the steps, and then go side by side (`build/parts.rs`). So the whole starts as light as they are, and the rest of the steps is for what they can do for each other, such as giving power.
A new piston tries power from up to four different segments (`POWERS` in `build/place.rs`): which one is best only shows once the glue is connected.
**Give a promising large graph one long build** (`--steps` 30 times the usual 4,000,000 / (40 + pistons)): that is worth more than many short ones.
Along the way it flies, each segment begins about 2.3 blocks ahead of the one that pushes it and behind the one that pulls it (`LEAN` in the same file), as in light flyers: layouts that begin like that end lighter.
`build --steps N --builders 1|2|4|8` sets how many builders work together; the result depends on the seed and on that number.
What changes a flyer are the *squeezers* (the list `SQUEEZERS` in `tools/src/construct/build/squeeze.rs`: a flyer in, a changed one out). One of them, `shift`, moves everything on one side of a joint by a block (`side.rs`): long chains get lighter by it, as their stretches seldom fit together at first.
`graph-construct squeeze DIR --mix NAME=TURNS,..` shows in about 5 s whether other turns for them are better, with small builds and by going on from saved
flyers; `--full` does the usual builds, about 90 s per mix. The test graphs are in `flyers/WIP/experiments/graph_constructor_20261216/timings`.
`graph-construct race TARGETS FILE.. [--seeds N] [--cap SECONDS]` measures what a faster builder is for: the time until a known PL is there, per timing file and
over all of them (the logarithms are averaged, so twice as fast counts the same for every graph). With `--patience 3` it lets the search stop by itself and shows the
PLs that it ends with. The targets are in `flyers/WIP/experiments/builder_speed_20261219/targets.txt`. One graph differs a lot from seed to seed: compare sums of many.
`--why` after `build`, `explore` or `fuzz` counts what the builder tried in vain, by reason.

**What builds may have besides the usual blocks** (all of it follows from the physics, nothing has to be switched on):

- Power through glue, smooth stone or glazed terracotta of any segment: an observer or lightning rod faces a block of another segment, and that powers the piston.
- A power block that holds two pieces of glue of its segment together: the back piece takes it along, and it pushes the glue right in front of it. No piston may hit that front piece itself. Read back from the flyer, the front piece is a segment of its own that the other one shoves along.
- A piston that is in stands in for a block of the segment that carries it (`build/stand.rs`): it pushes the piston in front of it along, and a pusher may fire at it and so push what is in front of it.
- Blocks of one segment push another one, without a piston, if they are right behind it whenever it has to move. The two may also move alike: `arrow 4 push 0 2` where 4 has the word of 0. A segment is one connected piece of glue, so glue, redstone block, glue in a row is two segments, and the back one pushes the front one.
- A redstone block that goes along with one segment for a part of the cycle and with another one for the rest, as pistons do (`build/shared.rs`, squeezer `power`). Not yet in symmetric flyers, and not yet for observers.

- **Pairs, for flyers that go up** (a line `up` in the timing): two pistons of which exactly one fires when their carriers go, while the other one goes along and fires later. Chunks have their turns in any order, so each of both has to be in the chunk of whatever moves the carrier of the other one. What such pistons can do comes
  from the team model (`team::racers`), which follows every order of updates. In the graph a pair is nothing new: two arrows to one segment that make a move each. The builder only makes sure that there is a place left for the chunk borders (`borders.rs`, `build/chunks.rs`), and the flyer that it writes has them there (`phase_x`, `phase_z`): **it only flies with its borders in that place.** Chunks are columns, so they stay there for
  ever. Not yet: flyers that go sideways (one border stays, the others come by: `Borders::keep` has to know where things are along x then, and `Heading::has_borders` say yes), teams of three or more, and the page (it cannot say that a flyer goes up).
  `graph-construct pairs MOVES CYCLE` lists all pairs that exist at a speed, in seconds. The estimate and its timing search use them for a graph with a line `up`, and `breed.py --up` makes graphs with them. What moves the carriers when one of the two fires may not be a pair itself: then nobody knows in which chunk that is done.

Pistons that take turns by chance may belong to different arrows: with `arrow 2 push 0 1` and `arrow 2 push 1 1` each of both pushes once per cycle in the long run.

In a long cycle a piston may fire more than once, each time at the same block. A pusher may also shove its victim along when its own segment takes it, and pistons may go along by chance, as in mv4. What a piston can do is in one place,
`tools/src/construct/behaviours.rs`: every order of updates is followed. `graph-construct behaviours WORD..` lists it for segments with these words (such as
010010010010), and `graph-construct known FLYER..` checks that it has everything that the pistons of real flyers do. The timing that `build` reads has a line
`word 0100..` per segment and lines `arrow VICTIM push|pull SOURCE [MOVES]`, and `dot 0 2` for a dot with lines from segments 0 and 2 (dots are numbered on from the segments, and an arrow can have one as its source); without any arrows every segment may move every other one. `given 3`: something outside moves segment 3, so this is a piece of an endless flyer; for those half of the new builds make chains of equal segments (steps, [notes](../flyers/WIP/experiments/steps_20261228/NOTES.md)). `fixed 3`: segment 3 keeps exactly the blocks that it has in the flyer of `--from`, where it has the same number, and the pistons that move it; everything else may change, and other segments may use its blocks. Locked segments in Explore (`--lock`) are the same thing. `build -o X.txt` writes a piece that `--from X.txt` goes on from.
The same graph always gives the same flyer. Built flyers get a quick check only: run the 80 cases before banking.

**Graph search.** `python tools/graph_search.py MOVES CYCLE PL` finds a carry graph of flat segments under a push limit, or says
that none exists under the rules of `estimate.rs` (needs OR-Tools and `graph-construct`; options in the file). `node tools/graph_pl.mjs "A>B 3" ..`
prints the estimate and the timing of one graph. `python tools/judge_estimate.py` builds many graphs at any timings to see how good the estimate is. Its `expected` is the PL that a usual build gets, with a fraction: whoever chooses between graphs that are not built yet goes by it. All heavy segments count, not only the heaviest, and those that pistons pull apart (see `strain`) or that have power for pistons elsewhere count as heavier than their load. Tools in JavaScript get it from `tools/constructor.mjs`, which compiles the constructor to WebAssembly like the page has it. `rows.rs` says which new arrows fit a graph whose segments make all their moves in a row: the page fades the segments that a dragged arrow does not fit.

**How long a build takes.** Steps are counted per piston, so a flyer of twice the size needs twice as many. One step should cost about the same whatever the size: its boards only cover what is close to the piston (`Window`), a path for glue is first looked for in a small box, and what gets stuck when a loose flyer is connected only undoes
what is around it (`route`). What still grows with the flyer: copies of the state and the weighing. From 22 to 42 segments a step takes 1.5 times as long (3 times until 2026-12-26), and 82 segments get a flyer in 15 s (before: none in 105 s).

## Which graph next? One score

`python tools/breed.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [--up] [START..]` looks for graphs with light flyers at any speed (`4/12` is 3.33 bps), from nothing or from flyers, timing files and logs. New designs come from walks on paper: from graph to changed graph, mostly to one that the estimate expects to get a lighter flyer, a hundred graphs per second, until nothing lighter comes. A search from nothing spends the first quarter of its time on that. A walk begins with random designs: half of them are one tree of pushes, the other half are 2, 3 or more equal copies of one, each some ticks after the one before, which can give each other start times that one tree lacks; such a graph then mostly changes in all copies alike. At every step it can build the lightest graph of a walk, a changed copy of any graph that it knows, or any graph once more. All of these get 1333 steps or 3, 9, 27.. times as many. Or it goes on from the blocks of a flyer that it has built or was given, with a graph that is changed a little (`change`) or the same one (`on`). Every build takes one thread, so JOBS is the number of threads. They are threads of one program that stays open (`graph-construct build --many JOBS`, in Python `Builders` in `tools/graphs.py`), so what their plans have in common is made only once: at odd cycles that is most of the work of a short build. `--up`: flyers that go up, with pairs. `--usual N`: designs have about N segments (any size can come); in a cycle of an odd number of ticks large graphs have so many different timings that planning them takes very long. What the estimate expects is also what the search believes of a graph that it has not built, corrected by how its own builds compared with that. Searches with another `--seed` end up at quite different graphs: after 15 minutes the PLs of five of them were up to 2 apart.
Nothing has an upper limit: size, steps, splits, reach, number of changes. **One number decides all of that: how much PL per second the step is expected to gain below the best flyer so far** ([tools/next_step.py](../tools/next_step.py)). EXE is a `graph-construct`; a copy of it, as a new build cannot replace a program that runs. OUT/log.jsonl has all builds, and the same command goes on from there.

How the score knows what to expect: every graph has a *level*, the PL with a fraction that a build of 12,000 steps gives in the middle. More steps lower it along a curve, builds of one graph differ by luck, and a changed copy is mostly somewhat heavier than its parent. A build makes the level of its graph better known, and a short one is also
worth what it tells about a long one. These numbers differ much between speeds (from 12,000 to 324,000 steps a flyer gets 0.3 PL lighter at 3 bps and 1.1 at 3.57), so every search learns its own while it goes on. They have to be learned from builds in order: graphs that get long builds are those that were lucky with short ones.
Size is never a penalty: the seconds are those of a flyer of 20 segments, and if large flyers gain more from long builds that counts for them, but never against them. `python tools/next_step.py LOG..` learns the numbers from logs and shows whether the chances come true for graphs that were left out.
Designs and changes of graphs are in [tools/graphs.py](../tools/graphs.py), the test in `tests/test_next_step.py`.

## How close is a flyer to the next push limit?

`graph-construct close FLYER..` says it in blocks: the PL, how many blocks are too many for the next push limit, and for the one after that. The PL alone does not tell: 15 in three segments is far closer to 14 than 15 in all of them. **Never use the mean load of the segments** (long light chains that do nothing make it better), nor
a sum over all segments: there was one, `worth`, and with it 40 segments that are all at 14 were behind a PL15 of 21 segments.

