# n4_41: two ladders at PL13 that make half of the pulls of their own back segments
3.33 bps, everything moves in a row (`mmmmww`). Built from the graph `graph.t` by the graph constructor (2026-12-28), notes in `flyers/WIP/experiments/special_front_20261228/`. The step after n4_40.

- s0 and s8 are the two back segments, half a cycle apart. Each gives 2 pushes to its own ladder (s1 to s7 and s9 to s15) and has its power from the front. Two of the four pulls of each are made here.
- Loads s0 to s15: 13 13 13 11 12 12 13 13, 13 13 13 11 12 12 13 13. Push limit 13.
- Outside, with forced moves: s16 to s19, that pull s0 and s8 twice each. **Who builds on it replaces those.**
- 80 of 80 samples in all three orders, 8 cycles, recurrence `bounded`.
- `blocks.txt` is for the builder, as in n4_40.
