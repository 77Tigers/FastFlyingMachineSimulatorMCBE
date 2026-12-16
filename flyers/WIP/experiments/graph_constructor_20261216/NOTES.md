# Graph constructor (2026-12-16, branch graph-constructor)

Carry graph in, working flyer out, fully automatic. Plan and rules: [GRAPH_CONSTRUCTOR_PLAN.md](../../../../GRAPH_CONSTRUCTOR_PLAN.md);
progress with times: [CHECKLIST.md](CHECKLIST.md).

## How it works
1. `viewer/graph/timing.js` gives the timing: when every segment moves, and how every piston can spend the cycle.
2. `tools/src/construct/physics.rs`: everything moves along x, so for two blocks only their lanes and the x offset matter. A table per
   pair says which offsets ever go wrong, for any order of updates.
3. `timing.rs`: per move the kinds of piston that can make it, with the glue that carries it, the block that it pushes and its power.
4. `build.rs`: puts pistons where they cost least, joins the glue by shortest paths, then keeps taking out 1-6 neighbouring pistons and
   putting them back. 8 builders side by side; after each of 4 rounds the worst half goes on from the best half. The random numbers have a
   fixed seed and steps are counted, so the same graph gives the same flyer.

The graph fixes how many moves every arrow makes; the builder picks which ones (since 06:46), and may change that on the way.

Half of the builders look for symmetric flyers first (`build/symmetry.rs`): a turn or mirror around the x axis together with a shift in
time takes every segment to another one. Only one piece is placed, the images are copied. A shift of T ticks needs T x moves to be a
multiple of the cycle, because the flyer advances by whole blocks: at 3.33 bps 3 ticks (quarter turn) or 6 (half turn), at 3.75 bps 8,
at 3 bps 10, at 2.5 bps 4; at 3.57 and 3.13 bps only plain mirrors are possible.

On the website (Build button, `viewer/graph/builder.js`) the same code runs as WebAssembly, the builders one after the other.

## What helped
- About 20x faster steps (cost maps kept, only near the two segments, shorter paths first).
- Taking out neighbouring pistons together instead of random ones: about 1 PL lighter everywhere.
- Rows of redstone between a piston and the glue it pushes: some timings cannot be built without.
- Materials: some pairs of segments must be of different materials. If such pairs form an odd loop, the graph needs a third one and
  cannot be built with these pistons. Every failure left on the symmetric graphs that were tried is of this kind, but one.
- Letting the builder pick which arrow makes which move. One of many timings of the same graph was no help: the graphs with a gap have
  exactly one.
- Sorting the candidate places by their cost with the blocks that ride along, and stopping when no other place can win.
- Symmetric flyers: 3.75 bps PL26 -> 25, `hexagon_skip_333` 27 -> 24-25. Not better everywhere, so half of the builders go without.
- No use: looking only at the nearest segments per piston, fewer candidate places.
- Settings (heat, number of candidates, noise) hardly matter.

## Free arrows
Given only the words (when every segment moves), the builder picks who moves what. With the words of the human 3 bps flyer this gave
PL11 (`bank/pl11/free_arrows_3bps`); with that flyer's own arrows it stays at PL12.

## Files
- `graphs.json`: bank graphs with 2-5 segments. `proposals.json`: proposed graphs.
- `built.jsonl`: graphs built by `graph_evolve.mjs` (`built_0410.jsonl`: by an older, weaker builder). `words.jsonl`: sets of words.
  These are short builds and were checked by the constructor only, not on the 80 cases.

## How light can it be
Best flyers per number of moves m in a cycle: 1.67 bps PL3, 2.5 PL7, 3 PL11, 3.33 PL15, 3.75 PL25 (m = 1, 2, 3, 4, 6). The first four
are 4m - 1, which would give 3.57 bps at PL19 (bank PL23) and 3.75 at PL23.
