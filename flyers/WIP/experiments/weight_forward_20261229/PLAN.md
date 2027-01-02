# Weight forward (2026-12-29, 18:34 to midnight)
**Goal, both equally:** learn which steps make a graph lighter, and PL13 at 3.33 bps.

**Rules:** weight goes forwards or sideways (to another chain, other start times), never backwards. One line why before a graph is built. Starting PL does not matter, look at how it falls. No random search. Failures are written down. If time is short, cut speed first. A change of the builder stays only if flyers get lighter in the same time. Novel flyers into the bank after 80 cases.

| what | state |
|---|---|
| 1. Easy speed-ups (until 20:00 at most) | done: x0.86 of the time |
| 2. Tricks that real flyers use and the builder does not, a piston that pushes a piston first (45 min) | done: list in NOTES |
| 3. Where the 7 blocks too many are; the PL14 record taken apart to a plain loop (30 min) | done, see NOTES |
| 4. About 10 weird, pretty backs, 3 or 4 steps each, then the best 2 or 3 and an odd one | done (NOTES 4, 5, 8) |
| 5. A step that keeps working goes into breed.py, test at 3 bps | the better `burden` (NOTES 7), applied |
| 6. Last long builds near the roots without a loop, notes, research log, whole numbers in the estimate | done |
| 7. Tricks chosen by the user: what they could save, and a first try of power through any glue | done: no gain yet, NOTES 9 |

## Later
- Power block that goes along with several segments in turn, then piston through piston
- Why two graphs get no flyer with power through any glue, and what powers tm_7pl_2.5bps
