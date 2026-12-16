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

## What helped
- About 20x faster steps (cost maps kept, only near the two segments, shorter paths first).
- Taking out neighbouring pistons together instead of random ones: about 1 PL lighter everywhere.
- Rows of redstone between a piston and the glue it pushes: some timings cannot be built without.
- Materials: some pairs of segments must be of different materials. If such pairs form an odd loop, the graph needs a third one and
  cannot be built with these pistons. Every failure left on the symmetric graphs that were tried is of this kind, but one.
- Settings (heat, number of candidates, noise) hardly matter.

## Free arrows
Given only the words (when every segment moves), the builder picks who moves what. With the words of the human 3 bps flyer this gave
PL11 (`bank/pl11/free_arrows_3bps`); with that flyer's own arrows it stays at PL12.

## Files
- `graphs.json`: bank graphs with 2-5 segments. `proposals.json`: proposed graphs.
- `built.jsonl`: graphs built by `graph_evolve.mjs` (`built_0410.jsonl`: by an older, weaker builder). `words.jsonl`: sets of words.
  These are short builds and were checked by the constructor only, not on the 80 cases.
