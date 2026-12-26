# Builds of 2026-12-25

Every graph that was built that day with what came out, about 26,000 lines: what a score for flyers can learn from. One file per run, `EXPERIMENT__RUN.jsonl.gz` (it was `flyers/WIP/experiments/EXPERIMENT/out/RUN.jsonl`, which git does not keep). One JSON object per line. The fields differ:

- `loads`: blocks that each segment moves. `null`: could not be built.
- the graph: `graph` (text or JSON), or `words` / `w` (per segment a 1 for every tick at which it starts a move) with `arrows` / `a` ([victim, push or pull, source, moves]).
- `parent` or `of`: the flyer that it was made from, by polishing or longer building; `rung`, `stage`, `how`: with how much work.
- `est`, `extra`, `parts`: what the estimate said about the graph.

The numbering of the segments of `loads` and of the graph is not the same in the runs of `hood.py` before 14:00 (see the notes of graph_guess_20261225). Some runs contain lines of earlier ones.
