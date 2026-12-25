# lab-inner: the same work faster (2026-12-25)

**Status 02:30:** done. All steps together against the unchanged builder (3000 steps, 2 seeds, 12 graphs, both orders): x0.853 +- 0.020 CPU time, the same flyers everywhere. Graphs of 11 to 32 segments x0.78 to 0.83, 5 to 9 segments
x0.82 to 0.96. No 2x: the time is spread thin, and no part grows out of hand any more that was found.

## How it was measured

- Old, new, new, old right after each other, per graph and seed, ratio of CPU seconds. Other agents load the computer: the ratio of one graph is only good to about 5 to 10%.
- A sampling profiler in Python (stops all threads, walks the stacks, reads the pdb with inlined functions; exe built with `CARGO_PROFILE_RELEASE_DEBUG=1`).
- Tools are in the scratchpad of the session, folder `inner`: `prof.py` + `p.sh` (profile), `cmp.py OLD NEW STEPS SEEDS` (compare), `b.sh NAME` (build and keep the exe), `base.exe` (unchanged builder), `w1`..`w5.exe` (after each step).

## Where the time went at the start (share of CPU samples)

- Taking and giving back memory: 16 to 25% on all graphs.
- What a state weighs (`weights`): 14 to 16% in two graphs of 13 and 32 segments, 25% in two of 12 and 20, 4 to 11% with 6 segments.
- Looking for the cheapest place (inside `Area::lanes`): 9 to 13% with 20 and 32 segments, 19 to 22% with 12 and 13, 28 to 40% with 6. A third of that was going through all sets of glue per lane, a third adding up prices per set.
- Putting together the changes of a team (`graft`): 8 to 12% on large graphs; all four builders of a team do the same work there.
- More than half of the thread samples were waiting. That costs no CPU time, but clock time.

## Steps (1000 steps, 1 seed, old and new in both orders; the flyers are the same after each)

| commit | what | time |
| --- | --- | --- |
| `617261fa` | the weights of a state go along with it; a column only looks at segments that touch it | x0.953 +- 0.034 |
| `5db01796` | a tree of the sets of glue, prices only when asked for | **x1.008 +- 0.014: no gain**. (An earlier run at 4000 steps, cut off by a time limit, had looked like x0.95 to 0.99 on most graphs.) The later commits build on it |
| `d04b4ac4` + `3fb9c714` | glue in one list (`lists.rs`), images without memory of their own, `connect` stops early, atoms handed on, boards kept; `riding` once per kind of spot, `graft` without all pairs | x0.949 +- 0.029 together, not measured apart |
| `67973379` + `5438a214` | clashes are read without waiting for each other, fewer short-lived lists; clippy | x0.938 +- 0.028 |

The errors are over the graphs; single graphs swing by 5 to 15% as other agents load the computer. Clearing only what a price map filled, tested alone, gave x0.992 +- 0.027: nothing.

Mistakes on the way that the comparison of flyers found: a relay whose source has no room leaves its glue behind (the old code does that too, and the next try has to see it), and a segment without glue but with ghosts may start anywhere.

## How the cost of a step grows (from the code, not fitted; N blocks, P pistons, n segments)

- Linear in N: copying a state, its list of atoms, `Lanes`, `touching`. `room` goes through all N atoms for every block that it checks.
- `weights`: was P x n for clearing and counting, now P x (segments that touch a piston).
- `remove`: was sources x P, now sources + P. `graft`: finding the changes was P^2, now P. `Joined` with shoves: n^2 sets per copy of a state, now shared.
- `free` and `costs`: lanes of the area x segments that may give power. In a large graph up to 20 segments; this is the largest part that still grows with the graph.

## Where the time goes now (32 segments, share of the samples that work; about 170 samples, so +- 3%)

Inserting pistons about 75%, of which `free` 14%, looking for the cheapest place 12%, joining 11%, `weights` 9%. Memory about 18%, `graft` 9%.

## Did not work

- `lto = "fat"` with one codegen unit: x1.126 +- 0.027, so slower, and it takes 4.5 minutes to build.

## Open question

Once, mv4_six_segments (4000 steps, seed 1) gave another hash in one of four runs of w1 and w2. 14 more runs each of base, w1 and w2 were all the same. Not known: which exe, and whether that run failed or gave another flyer. All
comparisons after that were the same (apart from the two mistakes above). Suspect if it comes back: something shared between threads that depends on who comes first.

## Next

1. Waiting: more than half of the thread samples wait for the slowest of a team, so clock time could gain more than CPU time. Needs another order of the work, so other flyers.
2. All four builders of a team do the same `graft`. One could do it and send the result: up to three quarters of 9%.
3. `free` and `costs` per segment only in its own box instead of the area of all.
4. `room` with atoms by lane instead of a walk through all.
