# The estimate for every timing: plan until 13:00, 2 January 2027

**Goal (Ruben):** "you should DEFINITELY spend a bunch of time improving the estimate for weird timings IN GENERAL. for ALL SORTS of weird timings". End goal behind it: PL12 above 3 bps.

**Rules:** long jobs only through `python tools/boxed.py`, one at a time. Branch `estimate-timings`, merge only with Ruben. Never a mean of loads over segments in a score. No table per timing: rules that follow from the moves, the slack and who can power whom. Timings that are set aside are never looked at while fitting. mmmmww must not get worse. Novel flyers into the bank. Every finding applied or the reason noted.

| goal | state |
|---|---|
| 1 real builds for all sorts of timings, with the same effort for each; some timings set aside; how wrong is the estimate now | done: 1,200 builds |
| 2 what it misses: double pulls, rhythms of neighbours, step between segments, power 1 rt off, two shots per cycle | done |
| 3 repair with general rules in `estimate.rs` | done |
| 4 proof on the timings set aside: does it choose better graphs to build | done |
| 5 use: graph searches at 3.08 bps, then at the best other timing above 3 bps | done: no record; 5/16 PL20 |
| 6 a back that starts two chains 1 rt apart; do long double chains gain | done: all light flyers have it |
| 7 short report | open: [REPORT.md](REPORT.md) |

## Later

## Log

What was found is in [NOTES.md](NOTES.md).
