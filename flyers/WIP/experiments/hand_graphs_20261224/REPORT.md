# Report, 2026-12-24 (08:25, extended 11:40)

**PL14 at 3.33 bps**: still stuck. 40 long builds all stopped at PL15: the back or the segment that pushes it always ends at 15.

**Lower PLs at higher speeds**, all banked, 80/80 cases. One rule (`nk.py`) makes the graph for m moves in 2m + 4 ticks.

| bps | 3.75 | 3.89 | 4.00 | 4.09 | 4.17 | 4.23 | 4.29 | 4.33 | 4.37 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PL before | 23 | 30 | 33 | 37 | 42 | 44 | 48 | 52 | 57 |
| PL now | 22 | 27 | 30 | 35 | 38 | 42 | 45 | 51 | 53 |

**Fewest blocks**, all banked, 80/80 cases. Two or three segments each, with a high PL (`small.py`).

| bps | 3.00 | 3.08 | 3.33 | 3.57 | 3.75 |
| --- | --- | --- | --- | --- | --- |
| blocks before | 25 | 182 | 40 | 64 | 81 |
| blocks now | 23 | 43 | 25 | 35 | 40 |
| PL now | 21 | 29 | 23 | 34 | 38 |

**Three segments for any speed below 5 bps** (`trio.py`), banked, 80/80 cases: the same graph for every m, built from 4 to 100. m = 100 is
**4.90 bps**, the fastest in the bank (before: 4.69); PL520. 4.69 bps with 252 blocks (before: 1,723), 4 bps with 76.

**Builder**: planning time doubled with every extra move. At m = 25 it now takes 0.1 s instead of 53 s; 70 other graphs gave exactly the same
flyers and the tests pass. Branch `builder-long-cycles`, not pushed or merged.

**What did not work**: automatic changes to the hand-made graphs, a back that is only pulled (PL18 at 3.33 bps), glass instead of glue.

## 08:50 to 12:00

**3.57 bps at PL19** (before: 20), banked, 80/80: the loop at the back of the old record, cut and joined to a copy of itself. 22 segments.

**PL14 at 3.33 bps**: not found. The three segments at the back weigh 43 in every build and 42 is needed. A solver (`tools/exact_layout.py`) proves for the two nearest flyers that
no layout close to them gets there, even when all three change at once. It is not a matter of total weight: the average is 12.7 to 13.4 (`tools/riders.py`).

**PL9 at 3 bps** looks further away: it needs 6 blocks per segment on average and the best ever is 6.05.

**A short loop for every odd number of moves** (`odd.py`): flies for 3.57 to 4.41 bps after about 1,500 steps, but beats the long loop only at 3.57 bps. At 3 bps it gives PL12.

Void: "infeasible" answers of the solver from before 09:40, which were a mistake in the solver.
