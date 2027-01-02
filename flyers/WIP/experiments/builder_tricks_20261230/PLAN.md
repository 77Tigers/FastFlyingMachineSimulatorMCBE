# The night of 30 December: which graphs suit the new tricks?

**Goal:** lighter flyers after long builds, now that the builder has eight new tricks. Then a search that chooses graphs for them.
**Rules:** quality after long builds counts, speed later (easy speed-ups are welcome, none that costs quality). One score (`tools/next_step.py`), never a mean load, size never penalised, no caps.
At most 12 threads in all. No merge into master without the user. Simulators stay as they are. Logs stay in `out/`, good flyers go into the bank after 80 cases. Something interesting: follow it.

| # | Task | Result | State |
|---|---|---|---|
| 1 | Quality version: tests, push | done, 318cf82e | done |
| 1b | Old against new builder, the same long steps | stopped after 24 pairs, to give record flyers the time: 2.5 bps 0.00 (3 pairs), 3 bps -0.06 +- 0.04 (14), 3.33 bps -0.03 +- 0.05 (7). Half of them end at the same level, and 17 of 21 use a trick | done |
| 2 | Go on from the record flyers (`onward.py`, `out/onward.txt`) | all ten stay where they are with both builders, but seven_segments (2.5 bps): 5.80 -> 5.75, and ring8 5.86 -> 5.83 with 2,000,000 steps (old builder) | done |
| 3 | Many graphs shortly and long (`choose.py`, `out/choose.jsonl`) | 265 graphs, 1064 builds | done |
| 3b | **No graph search can ask for a segment that others only push along (trick 6):** `options` does not offer it, none in the database has one. Offer it, and let the estimate know it | offered (`Space.bumps`), known (`Way::bump`): bump graphs of PL13 to 19 were estimated at 9 to 11, now at 13 to 17. By the estimate a bump makes light graphs always heavier: the pusher weighs what it pushes. Tested, pushed (e6bfa0e4). Builds of such graphs: `choose.py .. bumps` | done |
| 4 | Which way to choose graphs is best in the same time (`chosen.py`) | both: the estimate chooses, a short build checks. Disliked graphs need no turn | done |
| 5 | Teach the estimate and the designs, test on graphs it has not seen | new `burden`, 0.03 to 0.15 PL lighter in all six tests (cda6d004). Large flyers were x60 slower, repaired | done |
| 6 | The best way into `breed.py` | first builds of 1333 steps (was 12,000): 3 bps 10.67 and 10.80 against 11.50 and 11.00, 3.33 bps a tie (22 minutes, 2 seeds each) | done |
| 6b | **Large flyers often start very badly and stay so** (found 11:25 at 3.57 bps) | repaired: `Price::about`, 8 tries to connect | test on ordinary graphs runs |
| 7 | Search at 3.33 and 3 bps with the repaired builder, large graphs above all; the best graphs of the database anew: done | | open |

## Later

