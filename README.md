# FastFlyer storage

This repository contains a versioned flyer file format, a chunk-oriented Rust
storage and simulation crate, and a Python editing library. The implemented
tick rules are described in [SIMULATION.md](SIMULATION.md).

The [format specification](FORMAT.md) defines the shared `.flyer` file. Both
implementations use only their standard libraries.

Python example:

```python
from fastflyer import Block, Flyer, Kind

flyer = Flyer(phase_x=3, phase_z=12, rng_state=42)
flyer.set((-2, 0, 0), Block(Kind.SLIME, moving=True))
flyer.set((-1, 0, 0), Block.piston(direction=0, sticky=True))
flyer.set_piston_blocks((-1, 0, 0), [(-2, 0, 0)])
flyer.save("example.flyer")
print(flyer.operation_counts())

loaded = Flyer.load("example.flyer")
```

The Python editor accepts negative coordinates. `save()` writes normalized
nonnegative coordinates without changing the editor. `Flyer.load()` returns
the normalized positions. The X/Z shifts are multiples of 16, so stored chunk
phases are preserved; Y begins at zero.

Useful editor operations include `get`, `set`, `remove`, `replace`, `fill_box`,
`clear_region`, `translate`, `rotate_y`, `mirror`, `copy_region`,
`paste`, `neighbors`, `blocks_of_type`, `bounds`, `iter_sections`,
`iter_chunk_columns`, `diff`, `validate`, `content_hash`, and `to_json`.
`operation_counts()` reports successful and failed top-level calls. An internal
`set()` inside one `fill_box()` call does not add to the `set` count. Counters
are never included in saved flyers.

Rust example:

```rust
use fastflyer::{Block, Coord, Flyer, Kind};

let mut flyer = Flyer::with_defaults();
flyer.set(Coord::new(-2, 0, 0), Block::plain(Kind::Slime, true)?);
flyer.save("example.flyer")?;
# Ok::<(), fastflyer::Error>(())
```

Rust stores occupied chunk columns in a map. Each occupied subchunk is a dense
4096-cell array; `columns()` and `Section::cells()` give the simulator direct
access to one subchunk at a time.

For a fresh checkout, install Python 3.10 or later and a Rust toolchain. The
viewer also needs Node.js 22 and npm. Run these commands from the repository root
for the full test suite, in this order:

```sh
npm ci --prefix viewer
cargo test --locked
cargo build --release --locked --manifest-path tools/Cargo.toml --target-dir target
cargo test --locked --manifest-path tools/Cargo.toml --lib
cargo test --release --locked --manifest-path fastsim/Cargo.toml --target-dir target
python -m unittest discover -s tests -v
npm test --prefix viewer
```

`cargo test` also compiles the viewer binary, which embeds Three.js files from
`viewer/node_modules`, so install its npm dependencies first. To test just the
Rust library without Node.js, use `cargo test --locked --lib`. Native Python
integration tests need the research binaries built by the command above;
their flyer fixtures are generated automatically in temporary directories from
tracked bank files. They do not need saved local experiment outputs.
On Windows, keep the checkout path short; the research archive has deeply nested
paths that can exceed the Windows path-length limit in a nested checkout.

The cross-language storage test runs the simulator for zero ticks to check that
Rust can read and rewrite a flyer created by Python.

Verified designs are kept in [`flyers/bank/`](flyers/bank/) alongside their
[`results.csv`](flyers/bank/results.csv) entries. Banked `.flyer` files are
eligible for version control; generated research candidates stay ignored.
Research sources, findings, and output conventions are described in
[`flyers/WIP/experiments/README.md`](flyers/WIP/experiments/README.md).

To run a saved flyer for four ticks:

```sh
cargo run --release --bin fastflyer-sim -- input.flyer output.flyer 4
```

The command prints a summary for each tick and writes the resulting flyer.

## Local 3D viewer

Build the same static site used on GitHub Pages, then start the optional
loopback-only local server:

```sh
cargo build --release --target wasm32-unknown-unknown --lib
cargo rustc --release --manifest-path tools/Cargo.toml --target-dir target --target wasm32-unknown-unknown --lib --crate-type cdylib
npm ci --prefix viewer
python scripts/build_site.py
cargo run --bin fastflyer-viewer
```

Install the Wasm target once with `rustup target add wasm32-unknown-unknown`.
The viewer simulates in the browser; the local server only serves files. You can
also preview `dist/` using any static HTTP server. GitHub Actions builds and
publishes the site to GitHub Pages; set **Settings → Pages → Source** to
**GitHub Actions** in the repository. Browser uploads remain local to the
browser and the bank is bundled into the published site.

Open `http://127.0.0.1:8765/` to browse, simulate, edit, and export flyers.
The viewer computes ticks on demand, keeps a bounded rewind history, and offers
optional per-action inspection. **?** in the bar explains the controls.
Simulation runs locally in the browser; the viewer does not write trajectory
files or change the `.flyer` format. The optional server binds only to
`127.0.0.1`.
The last opened flyer and its time-zero edits are autosaved in the browser's
IndexedDB and restored on reload. Local preview and GitHub Pages have separate caches.

**The page** has one thin bar, the flyer and its graph side by side with a strip below each (the blocks to place, and what the graph is at), and one
narrow column with all settings: Build, Make lighter, Graph, Pistons and Playing. What is set once (floor, camera, layout of the graph) is behind **Display** in the bar. Nothing lies on top of the flyer or the graph, and nothing that can be clicked moves while something is built.

**The graph.** Beside the flyer stands its carry graph: slime and honey segments are nodes,
and an arrow X → Y counts how often per cycle a piston brought by X pushes (blue) or pulls (red) Y. Flyer, Both and Graph in the bar
choose what is shown; the line between them moves. A small dot is a node too, but no segment: any of the segments with a grey line to it may bring the pistons of the
arrows that come from it. Opened flyers have one where the random update order decides who brings a piston, as in mv4. A worker runs the flyer 600 ticks, or up to 6,200
to see all who may; where a move is a push at one time and a pull at another the number is an average, shown as `~1.5` (a piston that fires once in a few cycles makes the cycle that much longer instead). A number in a node is measured on the
flyer in view: the size of the segment's heaviest move. Point at a node or arrow to see it in the flyer, click to keep it.
The bar under a
segment shows when it moves during a cycle; point at it to see what its heaviest move takes along.

In **Edit** mode (shared with the flyer, X) the graph can be changed: double-click adds a segment, Shift+click on a segment selects it as well or no longer, Shift+click elsewhere adds a segment with an arrow from each
selected one, Ctrl+click on a segment draws those arrows to it, dragging from a segment an arrow to another one or to a new one (left push, right pull or S held; again for one more per cycle). Dropped on an arrow, it lets this segment bring the pistons of that arrow as well: a dot comes there, and goes again with its last but one line. The builder may use all of those or only some. Click an arrow for one more, Shift+click for all that its segment misses,
right-click for one less; right-click deletes a segment. Drag pans, Shift+drag selects; Ctrl+C and Ctrl+V copy the selected part as JSON
(`text.js` has the format). Several selected segments have a handle: dragging it turns and scales them, a click flips them (moving segments by hand in the Camera layout locks it). Keys go to the half that was clicked last, which has a bright border; the click that chooses it changes nothing; one undo (Z, redo Y) covers blocks and graph. After a change the flyer is
not up to date, and the numbers end in `?`: what was measured plus how much the estimate of the graph changed, but at most one more than the
estimate. Above it stand two of them, such as `11–13?`: what a very good build may reach, and what a usual one gets (both in the constructor: `tools/src/construct/estimate.rs`, its timing from `schedule.rs`, which keeps the words of the flyer in view where it can). **Graph** on the right
switches what the graph shows: a bar for when each segment moves (blue pushed, red pulled; pointing at an arrow lights its moves), length,
a small grey number where the graph alone needs another load, the heaviest segments with the arrows that make them long by the estimate
(white glow), and what moves while the flyer plays (under Display). Pointing at a segment gives its length, and on the arrows how many blocks longer they
make it (it could be that much shorter without that arrow, by the estimate, if the others stay as they are); pointing at an arrow shows the same under the segments. There is also the
layout, used when a flyer is opened or another one is chosen: back to front (from bottom to top or from left to right, about; a graph that is only a ring is a circle), the main ring on a circle with all that hangs on it
wound around it, or the bodies as the camera sees them: they follow it while it turns, which is the default. With **Auto tidy** (under Display, off at first) they are arranged when it has been still for half a second; **Lock** next to it keeps the graph as it is. **Tidy** untangles what is drawn and keeps its orientation. Moving segments is never an undo step, and undo leaves them where they are (`view.js`, in a worker: `arranger.js`). A new segment goes
where the mouse is. An arrow that is the only one between two segments is straight.
**Build** says whether a change of the graph makes a flyer for it. The constructor below runs as WebAssembly in eight workers (`panel.js`, `maker.js`), and the lightest flyer so far is shown about once a second.
It builds in rounds: one anew, one from the lightest flyer so far, then both with twice the steps, and so on. It stops when it has done 3 times the
work that it took to get to the lowest PL (and at least a quarter of `usual_steps`), counted in steps, so the same graph gives the same flyer on every computer.
Half the first round starts from the flyer in view, so segments that still move the same keep their blocks. Opening a flyer never builds.
The flyer and its graph are saved in the browser together. **Link** copies a link that holds both (`packLink` in `flyer-io.js`; the part after the #, which no browser sends to the site).
Pointing at the push limit shows the heaviest move: its blocks and piston in the flyer, and its arrow.
**Make lighter** is one list of lighter flyers of the same speed: the suggestions below, and what **Explore** finds. It first builds this graph as light as it gets,
then it makes small changes of the graph; the flyer in view stays until one is clicked. **Auto** puts every lighter one in view until it is stopped (one undo step). **May change**
says what they may do to the graph: nothing (`--same`; with Auto it improves the blocks of this graph until it is stopped), moves and arrows (no flyer may have fewer segments, `--keep`), or anything.
**Effort** is how many times the usual work goes into trying each suggestion, and into Explore before it stops.
Segments that are locked (P) keep their blocks, their moves and the pistons that move them (`--lock 0,3`). A segment gets other moves, goes, is split or joined to another one, all but a part of the flyer goes, or the cycle gets longer or shorter; the arrows are
free. Every builder keeps the lightest few flyers of every size and changes one of them at a time, and they share what they find
(`tools/src/construct/build/explore.rs`, what pistons can do for such words is in `ways.rs`). It stops when three times the work that the lowest PL took
brought nothing lower. `graph-construct explore FLYER SECONDS [SEED] [OUT]` does the same.
The **blocks** below it are what a new flyer may be made of: a click leaves one out. A timing file has a line `without honey rod` for that, `explore` takes
`--without honey,rod`. With Explore that goes for pistons and sticky pistons as well; otherwise the arrows say which pistons there are.

**Suggestions** are small changes of the graph that should lower the PL and keep the speed: `suggest.js` searches up to three
changes together by the estimate, from four suggesters (shorten a long heavy segment, give the second pusher the power, fewer partners,
a new helper segment) and random changes in turn, in a worker (`suggester.js`), and while nothing else is built the best are built from the flyer in view
with four workers, a short build each. Built ones show their real PL (no `?`) and come first; those that build no lighter go away.
Pointing at one shows it on the graph (white: added, faded: taken away), clicking makes it, and a built one brings its flyer.
`node tools/graph_suggest.mjs "A>B 3" ..` lists the suggestions for a graph; `--test FILE.. [--verify K]` compares the page's mix, the
suggesters alone and random changes, by the estimate and by building the K best from the flyer.

**Graph constructor.** `node tools/graph_build.mjs [--cycle RT] [-o OUT.flyer] "A>B 3" "B<A 1" ..` builds a flyer from a carry graph (`"A-dot1" "C-dot1" "dot1>B 3"`: A or C may bring those),
in about a second for small graphs. It needs `target/release/graph-construct` (build command under "Research tools"), which can also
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
A pusher may also shove its victim along when its own segment takes it, and pistons may go along by chance, as in mv4. What a piston can do is in one place,
`tools/src/construct/behaviours.rs`: every order of updates is followed. `graph-construct behaviours WORD..` lists it for segments with these words (such as
010010010010), and `graph-construct known FLYER..` checks that it has everything that the pistons of real flyers do. The timing that `build` reads has a line
`word 0100..` per segment and lines `arrow VICTIM push|pull SOURCE [MOVES]`, and `dot 0 2` for a dot with lines from segments 0 and 2 (dots are numbered on from the segments, and an arrow can have one as its source); without any arrows every segment may move every other one.
The same graph always gives the same flyer. Built flyers get a quick check only: run the 80 cases before banking.

**Graph search.** `python tools/graph_search.py MOVES CYCLE PL` finds a carry graph of flat segments under a push limit, or says
that none exists under the rules of `estimate.rs` (needs OR-Tools and `graph-construct`; options in the file). `node tools/graph_pl.mjs "A>B 3" ..`
prints the estimate and the timing of one graph. `python tools/estimate_fit.py` builds many graphs to see how good the estimate is, and fits the `expected` PL that it returns beside it. Tools in JavaScript get both from `tools/constructor.mjs`, which compiles the constructor to WebAssembly like the page has it.

**Multiplayer.** *Host session* creates an invite link; guests connect
browser-to-browser over WebRTC (signalled through public Nostr relays via
Trystero, so no server is needed). The host owns the flyer: guests explore and
simulate on their own, follow the host's Edit/View mode, and may edit only while
the host is in Edit mode. The code lives in `viewer/multiplayer/`; the
networking backend is chosen in `config.js`. Add `?transport=local` to the URL
to play between two tabs of one browser without any network, and run the
session and graph tests with `npm test --prefix viewer`.

## Bank speeds, filters, and updating the catalogue

The bank popup includes search, speed/block-count sorting, browser-generated
previews, and a best-speed-per-push-limit chart. Click a bar to open a fastest
flyer at that limit **among the current filter matches**; equal speeds are picked
randomly without touching simulation RNG. Browsing temporarily holds playback;
closing the popup resumes it, while opening a new flyer starts paused.
The default **At frontier** filter is applied after search, category, and
push-limit filters. It keeps limits beating the best lower-limit speed by more
than 0.002 bps, plus faster flyers at exactly one higher limit; for each kept
limit it shows every flyer within 0.005 bps of that limit's best speed.

Category tags are recomputed from the actual `.flyer` blocks during each site
build, not inferred from folder names. Selected tags must all match:

- **Pushing-only:** at least one piston, and every piston faces +X (sticky or normal).
- **Pulling-only:** at least one piston, and every piston is sticky and faces −X.
- **Observer-only:** no redstone blocks or rods. This can overlap either piston category.
- **No observers:** no observer blocks; other power sources are allowed.

Recompute the speed cache after adding/editing flyers or changing the simulator:

```sh
python scripts/update_bank.py
python scripts/build_site.py
```

The updater builds the Rust `fastsim-bank-stats` utility and simulates every
bank flyer for **10,000 ticks** with its saved RNG/phase. It runs on the fast
simulator in [`fastsim/`](fastsim/README.md), whose behaviour is identical to the
reference engine in `src/sim.rs` (checked tick by tick by its tests). It writes
`flyers/bank/catalogue.json`; commit this cache together with changed flyers.
GitHub Pages uses the cache without running benchmarks at deployment or in the
browser. Speed is minimum occupied X displacement divided by 1,000 simulated
seconds (10 ticks/second), not a short-term peak. Permanent block-kind counts
are compared at the endpoints; this is not an all-seed/conservation-per-tick
robustness audit. Missing, stale, or endpoint-nonconserving measurements show as
**Unmeasured** and are excluded from the chart. Hashes cover both flyer bytes and
Rust source/build configuration. Diagnostic `--ticks` values are supported by
the updater, but only standard 10,000-tick measurements appear in the chart.

## Research tools

Research diagnostics live in the separate cargo crate [`tools/`](tools/), outside the
root package: `scripts/update_bank.py` fingerprints `src/**/*.rs` and the root
`Cargo.toml` (plus `fastsim/`, which runs the measurements) for
`flyers/bank/catalogue.json`, so research tools must not be added to `src/`.
The research tools simulate with `fastsim` too. Build from the repository root:

```sh
cargo build --release --manifest-path tools/Cargo.toml --target-dir target
```

The tools crate has clippy's `all` and `pedantic` lints on (`[lints.clippy]` in
[`tools/Cargo.toml`](tools/Cargo.toml), with the few allowed ones and why);
`cargo clippy --all-targets --manifest-path tools/Cargo.toml` gives no warnings.
The simulators (`src/`, `fastsim/`) are left as they are.

The build produces `target/release/fastflyer-research` (`.exe` on Windows) with the
subcommands `measure`, `audit`, `trace`, `batch`, `screen`, `verify` and `samples`
(the standard 80 RNG/phase cases; `screen` and `samples` run in parallel, `--jobs N`,
default all cores). Syntax and interpretation are in
[`flyers/WIP/experiments/RESEARCH_RUNNER.md`](flyers/WIP/experiments/RESEARCH_RUNNER.md).
The Python wrappers in [`fastflyer/research.py`](fastflyer/research.py) call the same binary.

Other shared diagnostics in the same crate include `hoptrace FILE TICKS W0 PERIOD_TICKS` (per-slot role of every
piston and redstone block: fires on / rides which body; `HOP_POS=1` also prints each block's position at slot W0,
`HOP_REL=X` positions relative to body X per slot, `HOP_SLOT=1` uses 1-tick slots (needed for mv4, whose bodies move every 3 ticks); `HOP_CENTRE=1` each body's mean x y z) and `flyer-ledger FILE --period P` (every piston action with
its load). [`tools/carry_graph.py`](tools/carry_graph.py) `FILE.. [--json OUT]` gives a flyer's carry graph from hoptrace (skips 200 ticks, measures 400, or 6000 when the update order makes a number fractional; `--window` overrides): per piston its owner (the one body it pushes or pulls) and the bodies it rides, so edges carrier -> owner with the pushes/pulls per cycle credited to the body that last brought the piston (incoming totals = the body's moves), the pistons ever carried (a piston riding two bodies counts on both) and piston-slots per cycle (self loops = pistons riding their own victim), pushes/pulls received and piston riders per move per body, and body centres (also max riders and max load = blocks moved by its heaviest move, whose maximum equals the banked PL on all 9 picks; page: `flyers/WIP/experiments/bps_40_13_20261212/build_carry_library.py`). [`tools/graph_pl.mjs`](tools/graph_pl.mjs) `FLYER` or `[--cycle RT] "A>B 3" "B<A 1" ..` prints the timing and the push limit that a carry graph should need (the graph editor's estimate). [`tools/flyer_graph.py`](tools/flyer_graph.py) `FILE PERIOD_SLOTS` turns them into the body graph of a
flyer: each body's word, rigid pushes (X =rigid=> Y) and hoppers with their carriers (Y <= hop[Z]). [`tools/flyer_slices.py`](tools/flyer_slices.py) `FILE [--bodies]` prints a flyer as lane maps, one per
x layer (glue bodies lettered by mean x, p/s pistons, r redstone blocks), and with `--bodies` each body's cells per layer.
[`tools/spacetime.py`](tools/spacetime.py) checks a hand-made or solver-made design given as bodies (glue / redstone /
observer cells plus a move word, 6 slots unless `Design(slots=S, cycle_dx=moves)`) and once-per-cycle pistons (frozen in their fire slot and the next): occupancy,
destinations, carriers, drags, sequential-push hazards (pushes of one tick run one at a time and moved blocks stay
immovable for the rest of the tick), power per slot and per-push loads; `Design.to_flyer(slot)` exports a `.flyer`.  It does not check that a body
holds together: only glue sticks, so a body whose glue pieces meet only at a redstone block or observer falls apart
in the simulator; and new glue next to a non-firing piston sticks to it (found with `tools/spacetime_trace.py`).
[`tools/flyer_to_spacetime.py`](tools/flyer_to_spacetime.py) `FILE PERIOD_SLOTS [--check]` imports a working flyer into such a
Design (bodies, words, pistons with fire slots and victims, from `hoptrace`) and runs the checker on it.
[`tools/spacetime_route.py`](tools/spacetime_route.py) `route(design, boxes, budget)` adds the fewest glue cells to
such a Design so every body is connected and every piston has a carrier (CP-SAT over checker-filtered candidate
cells; `tie=` forces a symmetric answer, `caps=` bounds a body's cells, `conn='lazy'` uses separator cuts instead of
a flow model (every component off the root gets a cut, also one made only of added cells; a redstone block or
observer never joins two components; note that `route` leaves its answer in the design); `cand=` takes candidates precomputed body by body with `candidates(design, body, box)`, so a big box
fits in several short runs; `conn=[bodies]` connects only those bodies; `minload=True` minimises the max body load - cells plus moving pistons
next to the body's glue, per move slot - before the cell count; `maxload=N` caps that load instead (hard, for every body that has candidates; a dict `{body: N}` caps only those bodies - its rider count ignores pistons chained behind riders, so check the real load with `ticktime.loads`); `hint={body: cells}` warm-starts CP-SAT from an earlier answer and `maxadd=` bounds the added cells, so a minimisation can continue over several short runs). [`tools/spacetime_join.py`](tools/spacetime_join.py) `free DESIGN.pkl BODY --part I N` / `join DESIGN.pkl --order B1,B2,..` / `prune DESIGN.pkl --keep SKEL.pkl` (all with optional `--tie MODULE:FUNC`, the same tie as `route`) connects a design's bodies where `route`'s connectivity model times out: it caches each body's free cells (empty cells where one glue cell plus its image adds no checker error, in x chunks of < 5 s), then joins pieces (glue-connected; a redstone block or observer never joins two) by BFS over free cells to the nearest piece, re-checking after each path and banning a cell that adds errors (< 1 s a run); `--root`/`--seed` vary the result, `prune` drops added cells that are not needed.  It turned the carriers-only wmwmmm screw skeleton into the first closed W-class engine (`bank/pl56/wmwmmm_screw6`). [`tools/ticktime.py`](tools/ticktime.py) is `tools/spacetime.py` per tick for any period: bodies with tick words, pistons with fire tick and an explicit hopper move schedule, the simulator's state machine, power stage (redstone blocks, observer pulses 2 rt after their body's move start, observer hard power through glue), moving flags (a block that started at t-1 supplies no power at t but may already be dragged in t), and `to_flyer(g)` writes the orbit's state at any tick g with moving blocks, piston states 1-3 and moved-block lists, so odd-period orbits that are never at rest can be start files (40/13 bps: `flyers/bank/pl39/ring26_40_13_obs39.flyer`). `tools/spacetime_route.py` routes it too (period from `d.T`; `tie` may return a list; `force` fixes cells from earlier short runs). [`tools/rigid_ticks.py`](tools/rigid_ticks.py) `WORD SHIFTS [--pairs] [-v]` and [`tools/hopper_ticks.py`](tools/hopper_ticks.py) `WORD SHIFTS [--hold] [--near D,..] [-v]` (`--near`: only bodies at these shift differences carry or power a victim's pistons, i.e. ring neighbours) do the same per tick (1 rt) for any period, odd ones included (e.g. 13 rt for 40/13 bps): tick words ('m' = a move starts), the simulator's piston state machine (so a held sticky releases one tick after its source leaves), lanes (a piston and its victim's contact never hit, shove or drag), and in hopper_ticks hopping pistons with carriers and the rider floor (calibration: mmwmmw classes `m.m...m.m...` x {0,2,4} give 4). [`tools/lane_pool.py`](tools/lane_pool.py) `WORD SHIFTS --pistons P [--reps R] [--carriers K] [--gmax G] [-v]` is the lane-level version: each piston pushes one victim (the next block in its lane never changes, since every block keeps its (y, z)), keeps a gap to the victim's contact, and is moved only by adhesion - by the contact at gap 0 and by single carrier rods of a chosen offset interval (it slides on and off them) - with no shove into a resting contact and no carrier moving in a fire slot; it enumerates the periodic trajectories per (victim, carriers) and CP-SAT picks P of them covering every move once, minimising riders then rod cells. [`tools/pool_slots.py`](tools/pool_slots.py) `WORD SHIFTS --pistons P [--carriers K] [--stretch|--hops] [-v]` is the slot-level timing check with pooled hoppers: the cycle is two copies of WORD and a piston may fire several times in it (frozen 2 slots per fire, otherwise riding a moving body or idle, riding as many slots as a body moves), so it tests the bound pistons per body >= A/fires (40/13: 3.2) and minimises the largest riders; `--carriers K` keeps each piston on <= K bodies at one offset each (calibration: `mmmmww 0,2,4 --pistons 12 --reps 1` gives 4 riders, the PL15 tower floor). [`tools/rigid_slots.py`](tools/rigid_slots.py) `WORD SHIFT,SHIFT,.. [-v]` is a slot-level check for words of any period (e.g. 13 slots for 40/13 bps): bodies are rotations of one word, pistons are rigid on a host resting at f and f+1, and a piston fires at every slot its redstone block or observer powers it, so it may fire several times per period; CP-SAT covers every move once and minimises the most pistons on one body (`mmmmww` x 6 gives the tower floor 4). [`tools/slot_closure.py`](tools/slot_closure.py) `BODY ... [--assign]` asks the same model at slot level for a set
of body words only (`NAME=mmwmmw` or presets `M0`-`M2`, `T0`-`T5`): which push / pull, rigid host or hopper carrier
and power source can move every body in every move slot (race rule - a push right after its victim moved needs the
victim to carry the pusher then -, carrier rule, unique power offsets), and with
`--assign` the smallest possible maximum number of pistons riding a body in one move (CP-SAT, under a second).
`--given B,.. --base B:s=r/s=r,.. --cap B=N,..` fixes part of the set: the given bodies are already driven, carry
`base` riders per moving slot and may host new hoppers / rigid pistons up to `cap`; the floor is then over the rest
(e.g. a front's words against a finished ring's spare riders).
Every piston rides in all but two slots, so a word set where each move has its own piston averages 4 riders per move
in a 6-slot cycle: a body's load is at least its cells plus that floor.
[`tools/segs_of.py`](tools/segs_of.py) `PKL` reads a routed ring Design pickle (bodies `X0..Xn`, ring order by index) and
prints, per piston and per move slot u = t - f (u = 2..5; f and f+1 are its frozen fire / pull slots), which bodies
carry it: `O` owner, `S` successor, `R` predecessor, `+k` others; then the riders per body per move slot.  In a
push-then-pull mmwmmw ring the contact offsets allow only the segments O{3,4}, S{2}, S{4,5}, R{2,3}, R{5}.  R{5} is
invalid, because its contact lasts into the fire slot while the predecessor moves (see `carry_table.py`).
[`tools/contact_plans.py`](tools/contact_plans.py) `BODY ... [--nseg N] [--forbid A-B,..] [--only A,..] [--cap NAME=K@s1.s2,..] [--all-graphs]` is the plan version of that table: every carrier is one glue cell at a fixed x in its body's frame, which touches the piston whenever their x agree (also when the offset comes back later in the cycle); CP-SAT picks push / pull and a cover of at most N cells per move to minimise the riders, and prints the contact graph (carrier-victim pairs) the plan needs.  `--forbid` drops pairs, to see what a layout without them costs; `--only` plans only those bodies' moves (the rest are carriers); `--cap` limits a carrier to K pistons in the given slots only (e.g. a ring's spare under a front).  With one body per (y, z) column the graph is drawn in the plane, and a 2-fold symmetric layout must fix its outer face: the six-phase wmwmmm screw (octahedron, floor 4) and the 4-word front (K4, floor 5) have no such layout when the front is mapped to itself with a time shift (two separate 4-body clusters, one per half ring, avoid that); without the A-B pair the front floor is 7, the screw without offset-1 pairs (prism) 5.
`contact_plans.py ... --power --load [--ring] [--arrows]` estimates the real load of a word set instead: carrier cells + riders
on the worst body + 4 contacts + 2 power blocks, every piston powered (mmwmmw x3: 18, real rings 19), and prints the
plan as graph editor arrows; `--rank [--ring]` ranks sets of 2-4 words that way (stops after 5 s).
[`tools/carry_table.py`](tools/carry_table.py) `NAME=WORD ... [--fire F,..] [--victim NAME] [--sticky] [--pos OWNER]` (presets `M0`-`M2`,
`T0`-`T5`) prints, for a piston fired at F, the carry segments that every carrier word offers.  A segment is a run of
move slots with one constant contact offset; it is marked `!` when the contact is still there at the start of F and
the carrier moves at F, so it could drag the unfired piston.  The pusher's own victim is exempt.  The tool then lists
the exact covers of the piston's four move slots that use valid segments only.  `--pos OWNER` adds, per segment, the
carrier cell's x offset to OWNER at the starts of u0..u5 (piston at -1, or +3 with `--sticky`), the table used in
the mmwmmw floor note.
[`tools/spacetime_contract.py`](tools/spacetime_contract.py) `export(design, out, inputs={body: cap},
outputs=[...])` writes a Design as an extension contract (inputs prescribed by `drive.txt`, outputs natural) and runs
`tools/extension_contract.py` on both orders (`samples=True` for the 80-sample gate). Each input body must be one connected
piece in the sim (the drive moves the port's cell and what sticks to it): split bodies with loose RBs first.
[`tools/exact_layout.py`](tools/exact_layout.py) `FLYER --pl N [--free 0,3 | all] [--near 1] [--shift 2] [--hard] [--relays] [--rounds N] [--out OUT.flyer]`
asks a solver (`pip install ortools`) whether some segments of a flyer can change all at once so that none is over push limit N: any cell near them may be glue, power, a lightning
rod or an observer, any piston may move nearby. With `--hard` it only answers yes or no, and INFEASIBLE is a proof for that neighbourhood; with `--rounds` it keeps changing a few
segments at a time. It needs `graph-construct` (`--exe`), which reads and writes the flyers for it (`world`, `arrange`).
[`tools/riders.py`](tools/riders.py) `FLYER.. [--all]` says why a flyer weighs what it weighs: blocks per segment plus the pistons that it carries at each of its
moves. The average is a lower bound for the push limit of that flyer; what is above it is a matter of balance.
[`tools/spacetime_trace.py`](tools/spacetime_trace.py) `DESIGN.pkl OUT_DIR [before|after]` runs the prescribed sim
of such an export and, at every slot start, compares each model cell and piston with the sim block there; it prints
the first slot where they differ, with model names (to find why a design that passes `check()` fails in the sim).
`pl1-movegame KINDS W H [D] [--strict] [--mindrops]` decides exactly whether a set of
blocks can advance forever under the push limit 1 move law with power and timing relaxed (the PL1 move game,
[`flyers/WIP/experiments/pl1_constructor_20261202/movegame/`](flyers/WIP/experiments/pl1_constructor_20261202/movegame/README.md)), and prints a witness.
[`tools/pl2_ugame.py`](tools/pl2_ugame.py) `L NMAX [--seed Q|P|compact|R|S|G] [--pl K] [--sym 1|2|4 --radius R --seed-row Y,Z]`
searches flyers whose blocks each advance +X once per period L (observers may also make one shuttle visit), built
need by need (every block a mover, every piston a source) over difference constraints on u = L*x - arrival; finished
designs are checked snapshot by snapshot and then in the real simulator (20 seeds x phases). `--sym` searches only
designs invariant under a 2- or 4-fold rotation about row (0,0) (centre-row hubs feed every copy); `--restarts K
--budget N` samples bigger designs by randomised restarts (weak: it misses compact_slime at PL3); `--torus P` searches y-periodic infinite crystals (abstract check only); `--free-pulses K` / `--free-moves K` allow K injected
pulses / moves (diagnostic, abstract check only). Power options follow `power_stage` in `src/sim.rs`: rods,
observers (side row or same row), slime / glazed / smooth-stone relays fed by observers or faced by rods, and
shuttle visits of observers and rods. Sanity check:
`--pl 3` at L = 6 rediscovers `flyers/bank/pl3/compact_slime.flyer` (and its 2- and 4-copy symmetric versions).

The Python editor and native solver need no third-party Python packages. For the
optional offline synthesis scripts that use OR-Tools, NumPy or SciPy, install the
research extra from the repository root:

```sh
python -m pip install -e ".[research]"
```

Run research commands from the repository root unless their usage says otherwise.
Shell scripts with a `.sh` suffix require Bash (for example, Git Bash or WSL on
Windows); Python entry points and the compiled tools select the host executable
suffix automatically. Historical experiment outputs may require regeneration
from their constructors; the supported test suite builds its own fixtures.
The test workflow checks fresh checkouts on Windows and Linux.

The bank standard is speed: 80/80 RNG/phase cases clean and reaching the flyer's distance at 10,000 ticks
(exact recurrence is optional extra evidence, `samples --distance D`). To bank a flyer:
`python scripts/bank_add.py FLYER --name NAME [--samples CSV] [--dry-run]`.
