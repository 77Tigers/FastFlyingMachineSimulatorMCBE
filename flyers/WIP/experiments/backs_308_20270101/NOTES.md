# New backs at mmmmwwv (4 moves in 13 rt, 3.08 bps)

1 January 2027. Asked for: new designs of backs, some inspired by known ones and some that use the double pull fully. The record there is PL14 with 11 segments.

## What was tried

| how | builds | lightest level, short builds |
|---|---|---|
| [backs.py](backs.py): trees drawn from a grammar, double pulls preferred | 205 | 16.80 |
| `backs.py --like`: 48 graphs of the bank at other speeds, retimed, pulls made double, ends cut off | 194 | 16.67 |
| [hand.py](hand.py): one to three ladders or a trunk with a fork on one root, built link by link from the start times that are possible; backs pulled 2 + 2 included | 82 | 17.67 |
| `breed.py` from the 2 + 2 and the 2 + 1 + 1 backs of `hand.py` | 52 | 18.0 |

The graph of the record gets 16.75 to 19 in builds of the same length. So the best of the first two rows are as good at that stage.

With 60,000 steps ([longer.py](longer.py), 2 seeds):

| back | segments | level |
|---|---|---|
| the record's own back with a shorter front | 10 | 15.50 |
| **new**: pulled twice by its child, once by a grandchild, once by a second child; the trunk goes on with 2 + 2 | 8 | 15.75 |
| **new**: three segments that push each other in a ring, two double pulls around it | 10 | 15.80 |
| pulled by four different segments | 8 | 16.50 |
| `hand.py`, one ladder, 2 + 1 + 1 | 8 | 17.67 |

`breed.py` from all of these (40 minutes, 10 threads, 420 builds, 116 new graphs): nothing below 15.5. So PL14 stands.

The two new ones are in the bank at PL16: `back_pulled_by_child_grandchild_and_sibling_308` and `pushing_ring_of_three_with_double_pulls_308`.

## What was learned

- **A back that only two segments pull (2 + 2) is possible but heavy.** It has to move like mmvmmwv, there are 44 choices of start times, and nothing below 18.9 was built with it.
- Double pulls exist because there is 1 rt of slack, see the [report](../weird_timings_20270101/REPORT.md).
- **The estimate cannot choose between these graphs**: 14.7 was built at 22, 18 to 21 at 17 to 19. Real builds have to decide. It is on the list of things to repair.
- Graphs with many different rhythms take long to plan and build (up to 45 s for the smallest build).
