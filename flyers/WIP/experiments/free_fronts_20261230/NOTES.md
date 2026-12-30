# Can the back alone be PL13 at 3.33 bps, if the front may weigh anything?

30 December 2026. If yes, the front would be what keeps N4 at PL14. **From the record flyers: no.**

[records.py](records.py) goes on from the four PL14 records (21 to 24 segments; 12,000 steps, 6 seeds) with a test build in which the front segments count 6 blocks less ([relief.diff](relief.diff)), so that the builder does not care about them. "Ring" says how much still counts: 0 only the segments of the core, 1 and 2 also those one or two arrows away. Blocks too many for PL13 in what counts, best of 6:

| record | all count | ring 2 | ring 1 | ring 0 (6 or 7 segments) |
| --- | --- | --- | --- | --- |
| 21 segments | 8 | 7 | 7 | 4 |
| 22 | 10 | 10 | 9 | 3 |
| 23 | 10 | 10 | 8 | 4 |
| 24 | 7 | 7 | 7 | 3 |

- With the front free the back of 11 to 18 segments has at most two blocks fewer too many than the whole flyer with nothing free. So the front is not what stops PL13.
- Even the core alone is 3 or 4 blocks away, with all the others up to PL19.

Only for these graphs and from these layouts. Builds from nothing (`records.py STEPS SEEDS JOBS new FLYER..`) were not done.
