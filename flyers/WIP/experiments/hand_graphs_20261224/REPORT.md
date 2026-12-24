# Report, 2026-12-24 (written 08:25)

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
