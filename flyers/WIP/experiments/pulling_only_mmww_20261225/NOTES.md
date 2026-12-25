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
