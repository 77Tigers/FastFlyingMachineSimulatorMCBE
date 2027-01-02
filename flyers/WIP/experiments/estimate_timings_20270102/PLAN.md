# The estimate for every timing: plan until 13:00, 2 January 2027

**Goal (Ruben):** "you should DEFINITELY spend a bunch of time improving the estimate for weird timings IN GENERAL. for ALL SORTS of weird timings". End goal behind it: PL12 above 3 bps.

**Rules:** long jobs only through `python tools/boxed.py`, one at a time. Branch `estimate-timings`, merge only with Ruben. Never a mean of loads over segments in a score. No table per timing: rules that follow from the moves, the slack and who can power whom. Timings that are set aside are never looked at while fitting. mmmmww must not get worse. Novel flyers into the bank. Every finding applied or the reason noted.

| goal | state |
|---|---|
| 1 real builds for all sorts of timings, with the same effort for each; some timings set aside; how wrong is the estimate now | open |
| 2 what it misses: double pulls, rhythms of neighbours, step between segments, power 1 rt off, two shots per cycle | |
| 3 repair with general rules in `estimate.rs` | |
| 4 proof on the timings set aside: does it choose better graphs to build | |
| 5 use: graph searches at 3.08 bps, then at the best other timing above 3 bps | |
| 6 a back that starts two chains 1 rt apart; do long double chains gain | |
| 7 short report | |

## Later

## Log
- Set aside before any result was seen (never used for fitting): mmww+v = 2/9, 3/11, 4/14, mmmwmw at 4/12, N3.5 = 7/22.
