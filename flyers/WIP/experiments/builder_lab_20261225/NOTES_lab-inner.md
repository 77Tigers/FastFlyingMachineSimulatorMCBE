# lab-inner: the same work faster (2026-12-25)

**Status 01:53:** five steps, all committed cleanly. All of them together against the unchanged builder (1000 steps, 1 seed, 8 of the 12 graphs so far): the same flyers; graphs of 11 to 32 segments x0.79 to 0.83, 5 to 9 segments x0.80 to 1.14.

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

## Steps

1. `617261fa` The weights of a state go along with it, and a column only looks at segments that touch it: x0.953 +- 0.034 over 12 graphs (1000 steps, 1 seed), large ones x0.88 to 0.95.
2. "sets of glue that begin alike": a tree of the sets, prices only when asked for. Five of the six graphs with a complete comparison and more than 6 segments x0.94 to 0.99, one x1.01.
3. Costs only clears what it filled: x0.992 +- 0.027, so nothing that can be seen. It is part of the commit of step 4.
4. `d04b4ac4` All glue of a state in one list (`lists.rs`), images without memory of their own, `connect` stops early when nothing is apart: x0.916 +- 0.015 compared with step 3. In the same commit, not measured alone: atoms are
   handed on, the boards of `costs` are kept.
5. `riding` once per kind of spot, `other` in `graft` without comparing all pairs. Not measured alone.

Two mistakes on the way, both found by the comparison of flyers: a relay whose source has no room leaves its glue behind (the old code does that too, and it has to be seen by the next try), and a segment without glue but with ghosts may start
anywhere in the area.

## Did not work

- `lto = "fat"` with one codegen unit: x1.126 +- 0.027, so slower, and it takes 4.5 minutes to build.

## Open question

Once, mv4_six_segments (4000 steps, seed 1) gave another flyer in one of four runs of w1 and w2. Not seen again: 14 more runs each of base, w1 and w2 were the same. Which exe it was is not known, nor whether the run failed or gave
another flyer. `cmp.py` prints that now.

## Next

- Profile again.
- Tests and clippy.
