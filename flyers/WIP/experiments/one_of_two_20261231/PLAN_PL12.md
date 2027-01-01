# PL12 above 3 bps, going up, with pairs (night of 1 January 2027, until 12:00)

**Goal (user):** PL12 at more than 3 bps. A realistic result: knowing if pairs can get there, and the best flyer made with them.

**Rules:** no simulator changes; no mean loads; one score (`tools/next_step.py`); at most 12 threads; runs of at most 50 minutes; notes and data in this folder; findings into the shared tools with tests; check every claim with a real flyer; merge only with the user.

| step | state |
|---|---|
| 1. Which pairs exist at 3.33 bps, for all words | done: `graph-construct pairs 4 12`. mmmmww can be pulled for moves 1+2 (by mmwmmw or others), 2+3 and 3+4; mmwmmw itself by no pair |
| 2. Graph search with pairs: is PL12 possible by the weight rules? If not, what blocks it, and is PL13? | the exact search gives no answer (too large). Instead the estimate, its timing search and `breed.py --up` know pairs now: on paper half a PL better, PL12 is far away: done |
| 3. Build the best graphs, and the four-move ladder; check them in the simulator with their borders | done: PL17 and more with pairs, PL15 without. Not the way to PL12 |
| 4. 3.08 bps (4 moves in 13 ticks): `breed.py` only had half of its timings (even ticks only). With all of them PL17 at once (the record was 18), on paper as light as 3.33 bps: search there | open |
| 5. Put pairs into `tools/graph_search.py` and the docs, with tests; notes; commit and push | todo |
| 6. Report to the user | todo |

## Later
