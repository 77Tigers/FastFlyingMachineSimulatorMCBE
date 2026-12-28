# Strange tasks: where are the predictions wrong? (asked for by the user, 2026-12-25, 23:35 on)

The prediction is written down first, then it is built. The list: restraints on who moves whom (below), fewer kinds of blocks, exactly two segments, one long loop, a star, different timings in one flyer, very slow and very fast, one segment as light as possible.

## Restraints on movement (`strange.py`): always too optimistic, by 0.5 to 5 PL

For each restraint and speed the estimate looked for the lightest graph (60 s, two seeds, words in a row); the three best were built, 3 seeds of 40,000 steps, the best polished for 20 s. PL said, built and after polishing are in `predictions.json` (committed before anything was built) and `built.json`; `strange.py show` prints the table.

- Without any restraint the search ends at graphs that build at PL9, 14 and 20 at 2.5, 3 and 3.33 bps, while the estimate says 6.3, 12.3 and 17.4, and PL5 or 6, 9 and 15 are known. **Whoever looks for the lowest prediction finds what the prediction is most wrong about.** On graphs that were not searched for it is wrong
  by 1 PL as a rule.
- As restraints, "gives as much as it gets" (no hubs, no idle ends) costs least at 2.5 bps; "pushed as often as pulled" is bad at 3.33 bps (25).
- **The estimate is slow at 3.33 bps**: 36 graphs in a minute against 500 to 700 at 2.5 bps, because every program that starts works out anew what pistons can do between two words. `graph-construct estimate --many` stays open: 0.3 s in place of 1 to 2 s, the same answers on 151 graphs.

## Two segments (`two.py`)

All pairs of words, any moves: 2 of 34 pairs can be built at 2.5 bps, 3 of 125 at 3 bps, 5 of 580 at 3.33 bps. Best **PL8** (mwmw), **PL15** (mmwmw), **PL21** (mmmwmw), in 2 minutes from nothing; the bank has PL15 and PL21 too. For the PL8 pair PL7 is impossible within 3 blocks of room (solver, 24 s).

## Fewer kinds of blocks (`blocks.py`, 6 graphs, 3 seeds, 8,000 steps, what the flyers are worth)

| | all | no observers | only slime | no rods | power by observers only |
| --- | --- | --- | --- | --- | --- |
| ring8, 2.5 bps | 6.0 | 10.3 | 5.9 | 5.9 | 8.6 |
| seven segments, 2.73 | 11.9 | 18.5 | 12.8 | 12.2 | impossible |
| thirteen segments, 3 | 11.4 | 13.1 | 11.2 | 11.4 | 16.3 |
| five segments, 3.33 | 16.2 | impossible | 16.6 | 16.3 | impossible |
| six segments, 3.33 | 15.4 | 15.5 | 15.7 | 15.6 | impossible |
| wave7, 3.75 | 24.6 | 25.7 | 25.0 | 25.9 | impossible |

Two kinds of glue are worth 0 to 0.9 PL only (I had expected much more), rods 0 to 1.3, observers up to 6.6 or everything. The estimate knows nothing of this: it says the same every time.
