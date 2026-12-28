# n4_40: a front of two ladders at PL12 that takes only 2 pushes from each back segment
3.33 bps, everything moves in a row (`mmmmww`). Built from the graph `graph.t` by the graph constructor (2026-12-28), notes in `flyers/WIP/experiments/special_front_20261228/`.

- s0 and s4 are the two back segments, half a cycle apart. Each gives 2 pushes to its own ladder (s1 s2 s3 and s5 s6 s7), gets 1 pull back from s1 or s5, and has power from the front. Both weigh 12.
- The first segments of the ladders make each other's last move: s6 pulls s1, and s2 pulls s5.
- Loads s0 to s7: 12 11 12 12, 12 11 12 12. Push limit 12.
- Outside, with forced moves: s8 to s13, that pull s0 and s4 three times each. **Who builds on it replaces those.** They carry one piston each.
- 80 of 80 samples in all three orders, 8 cycles. Some pistons ride a block further every other cycle, so the recurrence is `bounded`.
- `blocks.txt` is for the builder: `graph-construct build --timing NEW.t --from blocks.txt`, with lines `fixed 1` .. in NEW.t for what has to stay.
