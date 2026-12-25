# The graph constructor

A carry graph in, a flyer out. The plan behind it is in [GRAPH_CONSTRUCTOR_PLAN.md](../GRAPH_CONSTRUCTOR_PLAN.md), the page that uses it in [VIEWER.md](VIEWER.md).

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
In every second builder, segments that play the same part in the graph share out their moves the same way (`tools/src/construct/build/mates.rs`).
What changes a flyer are the *squeezers* (the list `SQUEEZERS` in `tools/src/construct/build.rs`: a flyer in, a changed one out).
`graph-construct squeeze DIR --mix NAME=TURNS,..` shows in about 5 s whether other turns for them are better, with small builds and by going on from saved
flyers; `--full` does the usual builds, about 90 s per mix. The test graphs are in `flyers/WIP/experiments/graph_constructor_20261216/timings`.
`graph-construct race TARGETS FILE.. [--seeds N] [--cap SECONDS]` measures what a faster builder is for: the time until a known PL is there, per timing file and
over all of them (the logarithms are averaged, so twice as fast counts the same for every graph). With `--patience 3` it lets the search stop by itself and shows the
PLs that it ends with. The targets are in `flyers/WIP/experiments/builder_speed_20261219/targets.txt`. One graph differs a lot from seed to seed: compare sums of many.
`--why` after `build`, `explore` or `fuzz` counts what the builder tried in vain, by reason.
In a long cycle a piston may fire more than once, each time at the same block. A pusher may also shove its victim along when its own segment takes it, and pistons may go along by chance, as in mv4. What a piston can do is in one place,
`tools/src/construct/behaviours.rs`: every order of updates is followed. `graph-construct behaviours WORD..` lists it for segments with these words (such as
010010010010), and `graph-construct known FLYER..` checks that it has everything that the pistons of real flyers do. The timing that `build` reads has a line
`word 0100..` per segment and lines `arrow VICTIM push|pull SOURCE [MOVES]`, and `dot 0 2` for a dot with lines from segments 0 and 2 (dots are numbered on from the segments, and an arrow can have one as its source); without any arrows every segment may move every other one.
The same graph always gives the same flyer. Built flyers get a quick check only: run the 80 cases before banking.

**Graph search.** `python tools/graph_search.py MOVES CYCLE PL` finds a carry graph of flat segments under a push limit, or says
that none exists under the rules of `estimate.rs` (needs OR-Tools and `graph-construct`; options in the file). `node tools/graph_pl.mjs "A>B 3" ..`
prints the estimate and the timing of one graph. `python tools/estimate_fit.py` builds many graphs to see how good the estimate is, and fits the `expected` PL that it returns beside it. Tools in JavaScript get both from `tools/constructor.mjs`, which compiles the constructor to WebAssembly like the page has it.

## What is a flyer worth?

`graph-construct worth FLYER..` puts flyers in order by the push limit that they are worth, with a fraction: at that one only about 2 blocks would be too many. So it says how close a flyer is to the next push limits, at any speed. The PL does not:
which of two flyers ends lighter after the same polishing it only knows when their PLs are far apart. How this was tested: `flyers/WIP/experiments/joined_engines_20261225/closeness.py`. **Never use the mean load of the segments**: long light chains that do nothing make it better.
