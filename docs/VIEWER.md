# The page: flyer and graph

## Run it

`python scripts/serve.py` starts the server if it is not running, builds what changed and shows the address (`--as-it-is`: without building). The first time
it needs `npm ci --prefix viewer`. By hand:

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

## The page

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
**Moves** and **Cycle** below the graph are what every segment should get and in how many rt; empty they are the most that one gets, and the usual cycle for it. Opening or pasting a finished graph fills in the moves, so one move too many is marked at its segment (`5 of 4 moves`, the estimate leaves it out) and does not make it another, faster flyer. While an arrow is dragged, segments fade that it would not fit if all segments make their moves in a row (mostly the lightest).

**Suggestions** are small changes of the graph that should lower the PL and keep the speed: `suggest.js` searches up to three
changes together by the estimate, from four suggesters (shorten a long heavy segment, give the second pusher the power, fewer partners,
a new helper segment) and random changes in turn, in a worker (`suggester.js`), and while nothing else is built the best are built from the flyer in view
with four workers, a short build each. Built ones show their real PL (no `?`) and come first; those that build no lighter go away.
Pointing at one shows it on the graph (white: added, faded: taken away), clicking makes it, and a built one brings its flyer.
`node tools/graph_suggest.mjs "A>B 3" ..` lists the suggestions for a graph; `--test FILE.. [--verify K]` compares the page's mix, the
suggesters alone and random changes, by the estimate and by building the K best from the flyer.

**Multiplayer.** *Host session* creates an invite link; guests connect
browser-to-browser over WebRTC (signalled through public Nostr relays via
Trystero, so no server is needed). The host owns the flyer: guests explore and
simulate on their own, follow the host's Edit/View mode, and may edit only while
the host is in Edit mode. The code lives in `viewer/multiplayer/`; the
networking backend is chosen in `config.js`. Add `?transport=local` to the URL
to play between two tabs of one browser without any network, and run the
session and graph tests with `npm test --prefix viewer`.
