# PL6 graph at 2.5 bps, built (2026-12-15)

The 5-segment graph from `tools/graph_search.py` (graph PL6), built by hand with the graph's own timing.

- **Graph:** A pushes B and C; B and C pull A; B and C each push D and E; D pulls B, E pulls C.
- **Timing** (2 rt slots, 4 per cycle, +2 per cycle): A `.m.m`, B `mm..`, C `..mm`, D and E `m.m.`.
- **Result:** [pl6graph_25bps_pl9.flyer](pl6graph_25bps_pl9.flyer) flies at PL9, 2.5 bps, 80/80 (`samples --distance 200`). PL8 fails.
- **Loads** (`python build.py`): A 4, B 7, C 7, D 9, E 9. D and E each carry 5 glue, 2 redstone blocks and 1 observer for the three pistons they power, plus one rider. The graph's PL6 puts that power on lighter segments; moving it there is the way to PL7-8.

`python build.py OUT.flyer LIMIT` checks the design with `tools/spacetime.py` and writes the flyer.
