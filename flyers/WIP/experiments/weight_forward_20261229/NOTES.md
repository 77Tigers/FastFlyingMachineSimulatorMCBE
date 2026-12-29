# Weight forward (from 2026-12-29 18:34)

## 1. Easy speed-ups
- Waiting for each other (a third of the time) was tried twice before: `lab-crew` and `LAG` (why_not_enough notes, 4 to 13% faster but +0.14 to +0.19 PL heavier). Not again.
- Another compiler setting, the same flyers ([fast.py](fast.py), 7 graphs, 3 seeds): counts of what it does while it builds (PGO) x0.86 of the time; `target-cpu=native` x0.99; PGO + fat LTO x0.96; PGO + v3 + one codegen unit x0.94. So PGO alone: [scripts/fast_builder.py](../../../../scripts/fast_builder.py), for long searches.
