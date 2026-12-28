# FastFlyer

**[Open FastFlyer in your browser](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/)**: watch the flyers of the bank, edit them, or draw a graph and get a flyer. Nothing to install.

Slime and honey block flyers for Minecraft: a simulator, a builder that makes a flyer from a graph, a page to see and edit both, and a bank of the best flyers.

**Push limit (PL)** is the heaviest move that a flyer needs, **bps** its speed in blocks per second. Lower PL at the same speed is better.

| where | what |
| --- | --- |
| [`src/`](src/), [`fastsim/`](fastsim/) | the simulator, and a fast one that gives the same results ([rules of a tick](SIMULATION.md), [file format](FORMAT.md)) |
| [`tools/`](tools/) | the graph constructor and the research tools ([constructor](docs/CONSTRUCTOR.md), [tools](docs/TOOLS.md)) |
| [`viewer/`](viewer/) | the page with the flyer and its graph ([how it works](docs/VIEWER.md)) |
| [`fastflyer/`](fastflyer/) | read, edit and save flyers from Python ([examples, also for Rust](docs/LIBRARY.md)) |
| [`flyers/bank/`](flyers/bank/) | verified flyers by push limit ([standard and how to add one](docs/BANK.md)) |
| [`flyers/extension_bank/`](flyers/extension_bank/README.md) | parts of flyers with prescribed moves |
| [`2way_bank/`](2way_bank/) | flyers that can go both ways |
| [`formal/`](formal/README.md) | the simulator in Lean, and proofs about what no flyer can do |
| [`flyers/RESEARCH_LOG.md`](flyers/RESEARCH_LOG.md) | what is known, and what is being worked on |

## Quick start

Build a flyer from a graph in which A and B push each other twice per cycle (PL9, 2.5 bps):

```sh
cargo build --release --manifest-path tools/Cargo.toml --target-dir target
node tools/graph_build.mjs -o out.flyer "A>B 2" "B>A 2"
target/release/fastflyer-research measure out.flyer 1000
```

To run a saved flyer for four ticks and save the result: `cargo run --release --bin fastflyer-sim -- input.flyer output.flyer 4`.

## Set up and test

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
