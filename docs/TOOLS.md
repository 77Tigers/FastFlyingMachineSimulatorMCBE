# Research tools

Research diagnostics live in the separate cargo crate [`tools/`](../tools/), outside the
root package: `scripts/update_bank.py` fingerprints `src/**/*.rs` and the root
`Cargo.toml` (plus `fastsim/`, which runs the measurements) for
`flyers/bank/catalogue.json`, so research tools must not be added to `src/`.
The research tools simulate with `fastsim` too. Build from the repository root:

```sh
cargo build --release --manifest-path tools/Cargo.toml --target-dir target
```

`python tools/boxed.py [--gb 6] [--threads 12] COMMAND..` runs anything long on your own computer inside limits that Windows enforces: memory for all that it starts together, threads, low priority. One box at a time, others wait.
`python scripts/fast_builder.py` makes a `graph-construct` that is about 15% faster and builds the same flyers, for long searches (2 minutes).

The tools crate has clippy's `all` and `pedantic` lints on (`[lints.clippy]` in
[`tools/Cargo.toml`](../tools/Cargo.toml), with the few allowed ones and why);
`cargo clippy --all-targets --manifest-path tools/Cargo.toml` gives no warnings.
The simulators (`src/`, `fastsim/`) are left as they are.

The build produces `target/release/fastflyer-research` (`.exe` on Windows) with the
subcommands `measure`, `audit`, `trace`, `batch`, `screen`, `verify` and `samples`
(the standard 80 cases: random states, with the flyer where it is; `screen` and `samples` run in parallel, `--jobs N`,
default all cores). Syntax and interpretation are in
[`flyers/WIP/experiments/RESEARCH_RUNNER.md`](../flyers/WIP/experiments/RESEARCH_RUNNER.md).
The Python wrappers in [`fastflyer/research.py`](../fastflyer/research.py) call the same binary.

It also has `repeat` (after how many periods a flyer is exactly the same again), `snapshot` (the flyer after so many ticks)
and `cells` (every block at every even tick).

## Pictures

[`tools/picture.py`](../tools/picture.py) `OUT.png FILE..` is how we make pictures of flyers and graphs: it opens our own page without a window, so they look as in the simulator. Never draw them in another way.
A FILE is a flyer, a graph (`.t`, or the text that the page copies) or `LOG.jsonl:N` for the graph in line N of a log of builds; `"TITLE=FILE"` gives it a title. Several of them come next to each other in one picture. `OUT.jpg` is several times smaller: take that for what goes into git. `OUT.webp` or `OUT.gif` with one flyer lets it fly, in a loop without a seam (about a minute).

```sh
python tools/picture.py out.png a.flyer                         # the blocks
python tools/picture.py out.png a.flyer b.flyer --show both     # each with its graph next to it
python tools/picture.py out.png "Before=a.t" "After=b.t"        # graphs without a flyer: the loads are estimates, with a ?
python tools/picture.py out.png a.flyer --turn 90 --height 10 --tick 6   # from its right, a little from above, after 6 ticks
```

![a flyer and its graph](picture.jpg)

`--layout back` arranges the graph from back to front, `--heaviest` marks the highest loads, `--size` and `--columns` change the sheet. It needs `pip install playwright`, Chrome or Edge, and what the page needs
([VIEWER.md](VIEWER.md)). From Python: `pictures(out, [files], show='both')`. The camera is `lookAtFlyer` in [app.js](../viewer/app.js).

## What a flyer does

`flyer-trace VIEW ..` says what the blocks of a flyer do; without a view it lists them all with their options.

| view | shows |
| --- | --- |
| `bodies FILE TICKS FROM CYCLE` | blocks that move together, when they move and who pushes, pulls, carries and powers whom |
| `hops FILE TICKS FROM CYCLE` | slot by slot what every piston and power block does or rides on; mv4 and odd cycles need `--slot 1` |
| `actions FILE START END` | one line per action of a piston: place, load, materials, why it failed |
| `moves FILE CYCLE` | which glue bodies each action moves, and which the piston is on |
| `loads TICKS FROM LIMIT FILE..` | distance and a histogram of the loads, as CSV |
| `rear FILE TICKS FROM [LIMIT] [DISTANCE]` | whether a heavy piston gets near the rear |

[`tools/carry_graph.py`](../tools/carry_graph.py) `FILE.. [--json OUT]` gives the carry graph of a flyer: who brings the pistons that push and pull whom, with the riders and the load of every body.
It skips 200 ticks and measures 400, or 6000 when the update order makes a number fractional (`--window` overrides).
[`tools/flyer_slices.py`](../tools/flyer_slices.py) `FILE [--bodies]` prints a flyer as maps, one per x layer.
[`tools/exact_layout.py`](../tools/exact_layout.py) `FLYER --pl N [--free 0,3 | all] [--near 1] [--shift 2] [--hard] [--relays] [--rounds N] [--out OUT.flyer]`
asks a solver (`pip install ortools`) whether some segments of a flyer can change all at once so that none is over push limit N: any cell near them may be glue, power, a lightning
rod or an observer, any piston may move nearby. With `--hard` it only answers yes or no, and INFEASIBLE is a proof for that neighbourhood; with `--rounds` it keeps changing a few
segments at a time. It keeps the symmetry of the flyer, also when the turned half does the same half a cycle later, and then has to choose only for that half. It needs `graph-construct` (`--exe`), which reads and writes the flyers for it (`world`, `arrange`).
`--same`: exactly the same graph. Without it a piston may also be carried by another segment that moves at the same time, which is another graph.
`--any-graph`: the free segments may get another graph: any kind of piston may move them, and whatever moves at the right time may take those along. With `--rounds N` it looks for a lighter flyer whose graph changes a few segments at a time, each time as well as possible.
`--total` asks for the fewest blocks of all segments together that stay under the push limit, instead of the lowest push limit.
[`tools/chain_floor.py`](../tools/chain_floor.py) `MOVES CYCLE [--pl 14 12 10] [--steps=-2,0,1] [--turns same,quarter,half] [--pulls N]` (or `--unit "0 4 | 1>0:1 2>1:1 0<1:1 1<2:1"` for several segments that repeat together: when they begin to move, then who pushes `>` or pulls `<` whom how often; `--pair`: the unit is two segments that do the same at the same time, like the two strands of a double helix, and the second is a turned or mirrored image of the first; `--out FILE.txt` for `graph-construct build --from`) asks the same solver for the lightest *endless chain*: all segments alike, each a bit
later and further on than the one before. That is the floor for the front of a flyer. "none" is a proof for that way to line them up, within `--box`.

`graph-construct team WORD.. --member HALF:pull|push:CLASS:VICTIM+SEGMENT..` ([team.rs](../tools/src/construct/team.rs)) says what some pistons can do together between segments that move like these words, whatever the order of updates: which moves they always make, at which ticks the order decides, how many of them may sit out, and what has to touch them. Without `--lives` only the least of that.

[`tools/predict_pl.py`](../tools/predict_pl.py) `MOVES/CYCLE..` says how low the push limit can get at a speed, from nothing but the moves and the cycle (in rt), and which rhythm to try (`python tools/predict_pl.py 4/13 7/22`, or `--grid 34 3 3.4` for every speed between 3 and 3.4 bps).
`--measure mmwmmw mmmmwwv` works for any rhythm (m: move, w: wait of 2 rt, v: 1 rt): the builder makes a middle that repeats, and a whole flyer needs about 1.5 times its PL, less 1. To choose a speed by, not to compare graphs.

`graph-construct tile WORD --blocks N --pl N [--turns] [--wall | --tube | --ring | --alone] [--all | --best] [-o OUT]` ([tiles.rs](../tools/src/construct/tiles.rs)) (`-o`: also a piece of it as a flyer, for a picture, or as `X.txt`: its segments, blocks and pistons, which `build --from X.txt` can go on from although a piece cannot fly) fills all of space with copies of one segment (`101010100000` is mmmmww) and finds, per number of pulls, the
lightest: any copy may move, power or stand beside any other one, turned and shifted in time. The copies may start any number of ticks later, and a piston may hang on several of them in turn. `--blocks` means exactly so many blocks, not at most. It tries all segments of N own blocks, with all pistons and all steps from copy to copy, so what it does not find does not exist; that takes a
second for up to 5 blocks and minutes for 7. `--wall`: endless to the sides only, `--tube`: along one line only, so a chain or a bundle of up to eight turned ones, `--ring`: at most 8 copies around an axis, a real flyer, `--alone`: what a segment weighs just because it is moved like that.

`exact_layout.py --off RULE` leaves out a rule (like `whole`: segments need not be in one piece) to see what it costs, and `--pieces --rounds N` starts light enough and in pieces and then joins them.

[`tools/cases.py`](../tools/cases.py) `FLYER SEGMENT,SEGMENT.. --free 0,1 --near 2 --pl 14 [--time 30] [--seconds S] [--log FILE]` asks a hard question of `exact_layout.py` in parts, by where the pushers of those
segments are, and splits what has no answer again. "there is none within that room" is a proof for the cells within `--near` of the flyer, with everything else as it is.

[`tools/riders.py`](../tools/riders.py) `FLYER.. [--all]` says why a flyer weighs what it weighs: blocks per segment plus the pistons that it carries at each of its
moves. The average is a lower bound for the push limit of that flyer; what is above it is a matter of balance.

## Extensions

[`tools/extension_contract.py`](../tools/extension_contract.py) checks a part of a flyer whose other moves are prescribed, [`tools/extension_explain.py`](../tools/extension_explain.py)
says why a move is missing, and [`tools/extension_design.py`](../tools/extension_design.py) compiles a design into contracts ([EXTENSION_DESIGN.md](../flyers/docs/EXTENSION_DESIGN.md)).
The stored ones are in the [extension bank](../flyers/extension_bank/README.md). `extension-prescribe .. --save FILE` writes the flyer as it is after the last tick.

## Proofs

`pl1-movegame KINDS W H [D] [--strict] [--mindrops]` decides exactly whether a set of
blocks can advance forever under the push limit 1 move law with power and timing relaxed (the PL1 move game,
[`flyers/WIP/experiments/pl1_constructor_20261202/movegame/`](../flyers/WIP/experiments/pl1_constructor_20261202/movegame/README.md)), and prints a witness.
`lean-replay-export` writes a run for the replay check of the [Lean formalisation](../formal/README.md).

## Python packages and shells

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

## Older tools

The contract and column solver, the hand-design checkers (`spacetime.py`, `ticktime.py` and their routers), the slot and tick solvers and the one-off
programs went on 2026-12-24. All are at the git tag `before-salvage`: `git show before-salvage:tools/spacetime.py`.
