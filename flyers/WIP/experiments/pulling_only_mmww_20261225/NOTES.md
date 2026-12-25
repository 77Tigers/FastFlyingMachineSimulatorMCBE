# Only pulls, every segment mmww, 2.5 bps (the user's side goal, 2026-12-25)

Asked: PL12 or lower. **Done: PL11, `ten_segments_all_at_11.flyer`** (bank: `pl11/pulling_only_mmww_2p5`), 10 segments, all at 11, 20 sticky pistons that pull, no push, 80 of 80 cases.

- Who can pull (`graph-construct options 2 8 1`): the first move by one that starts 2 ticks later, the second by one that starts 4 ticks later. So a segment always needs two others, and only starts at 0, 2, 4, 6 go together.
- `pull.py EXE STEPS SEEDS STARTS..`: any segment may pull any other one, the builder chooses. 40,000 steps, 5 seeds:

| starts | PL of the builds | lightest |
| --- | --- | --- |
| one each (4) | 13 13 14 | 13 12 12 12 |
| 5, 6 and 6 segments | 13 to 14 | 13 13 12 11 10 |
| 0 0 2 2 4 4 6 | 12 13 13 13 13 | 12 12 12 12 11 11 11 |
| two each (8) | 12 12 13 13 13 | 12 12 11 11 11 11 10 10 |
| 0 0 0 2 2 2 4 4 6 6 | 13 (all) | 13 12 12 12 12 11 11 11 10 9 |
| **0 0 0 2 2 4 4 4 6 6** | **11** 12 13 13 14 | 11 (all ten) |
| 11 segments | 13 13 13 14 | 13 13 13 12 .. |
| three each (12), also with 200,000 steps | 12 12 12 13 13 | 12 12 12 12 11 .. |

Longer builds and polishing (80 s) of the others brought nothing. The spread between seeds is large, 11 to 14 for the same starts.

# Backward extensions that are only pulled (user, 21:58 to 22:20)

A segment behind everything that is only pulled, and so on for ever. **Possible at 2.5, 3 and 3.33 bps** (`extension.py`): each segment starts 2 ticks before the one in front of it, and move k is pulled by the k-th one in front. No growth backwards, and no two segments in front for each.
`partners.py`: which timings need the fewest partners? At every speed one timing can be pulled by a single other segment, the next one, 2 ticks later: mwmw, mmwmw, mmwmmw.

Load of a segment in the chain (`strands.py`, engines in front do not count, 2 or 3 seeds, 40,000 to 60,000 steps):

| | 2.5 bps | 3 bps | 3.33 bps |
| --- | --- | --- | --- |
| all moves in a row (mmww, mmmww, mmmmww), a partner per move | 8 to 9 | 17 | 24 |
| one partner (mwmw, mmwmw, mmwmmw) | 8 to 9 | 16 to 17 | 23 |
| in a row, two chains 4 ticks apart, free to use each other | 10 | 19 | 25 to 27 |
| in a row, three chains | 11 to 12 | 21 to 22 | 29 to 32 |
| one partner, two chains | 8 | 17 | 24 |

- So partners are not what costs, and chains beside each other do not help. **About 7 blocks per move that is pulled**: glue to touch, glue to hold, power, and the pistons that ride (4 pistons per segment at 3.33 bps, 6 at once). One piston pulls once per cycle at these speeds (`behaviours`: nothing fires twice).
- **How light can a link be?** The solver (`five_directions_20261224/chain_twice.py --by pull --lags 2 --steps=-2,-1,0`, an endless chain in which each segment is pulled by the next one, 30 ways to line up two neighbours, each within 4 x 4 x 6, 40 s each; `out/floor.log`):

| | exists | impossible in all 30 ways | open |
| --- | --- | --- | --- |
| 2.5 bps, mwmw | **7** (3 ways: 4 glue, 1 observer, 2 pistons) | 6 | |
| 3 bps, mmwmw | the builder's 16 | 11 | 13 (19 impossible, 11 open) |
| 3.33 bps, mmwmmw | the builder's 23 | | 16 (20 impossible, 10 open), 19 (15, 15) |

  So at 2.5 bps 7 is the lightest, 1 or 2 below what the builder makes. At 3 bps it is 12 or more. Only for neighbours as close as asked, and for the timings with one partner; mmww, mmmww and mmmmww were not asked.
