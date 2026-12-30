# The night of 30 December: which graphs suit the new tricks?

**Goal:** lighter flyers after long builds, now that the builder has eight new tricks. Then a search that chooses graphs for them.
**Rules:** quality after long builds counts, speed later (easy speed-ups are welcome, none that costs quality). One score (`tools/next_step.py`), never a mean load, size never penalised, no caps.
At most 12 threads in all. No merge into master without the user. Simulators stay as they are. Logs stay in `out/`, good flyers go into the bank after 80 cases. Something interesting: follow it.

| # | Task | Result | State |
|---|---|---|---|
| 1 | Quality version: tests, push | done, 318cf82e | done |
| 1b | Old against new builder, the same long steps (`out/versus_quality_*`) | | running |
| 2 | Go on from the record flyers (`onward.py`, `out/onward.txt`) | | waits for 1b |
| 3 | Many graphs shortly and long (`choose.py`, `out/choose.jsonl`) | | running |
| 3b | **No graph search can ask for a segment that others only push along (trick 6):** `options` does not offer it, none in the database has one. Offer it, and let the estimate know it | offered (`Space.bumps`), known (`Way::bump`): bump graphs of PL13 to 19 were estimated at 9 to 11, now at 13 to 17. By the estimate a bump makes light graphs always heavier: the pusher weighs what it pushes. To test on builds, then clean up, test, commit | open |
| 4 | Which way to choose graphs is best in the same time (`chosen.py`) | | later |
| 5 | Teach the estimate and the designs, test on graphs it has not seen | | later |
| 6 | The best way into `breed.py` | | later |
| 7 | Search at 3.33 and 3 bps | | later |

## Later

