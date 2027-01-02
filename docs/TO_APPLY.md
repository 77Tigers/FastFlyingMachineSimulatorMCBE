# Findings that still have to be applied

A finding is only done when the shared tools use it, or when the notes say why not ([CLAUDE.md](../CLAUDE.md)). This list came from going through all notes since 16 December against the code (28 December 2026).
Take a row out when it is applied and tested, or when a test says no (then write that into the notes that it came from). Put new ones in at once.

## Helped in tests, but no shared tool has it

| finding | how much | where it is now | where it belongs |
| --- | --- | --- | --- |
| **What the 30 best graphs at three speeds have in common**: one root, one segment with an odd word right beside it, the root pushes two, one more split close to it | all 30 | [pulled_roots notes](../flyers/WIP/experiments/pulled_roots_20261226/NOTES.md), 12:05 | `Space.tree` in `tools/graphs.py` makes splits and odd words anywhere |
| **Every kind of back gets its turn**: backs differ in which odd segments they have and how these are linked (`classes.py`), and a search soon only knows one or two kinds | N4: kinds that nobody had tried are at 14.67 and 15.0 after 10 to 60 minutes, the records are at 13.9 | [kinds.py, islands.sh, one_way.py](../flyers/WIP/experiments/weird_20261228/NOTES.md) | a choice in `breed.py` that gives a new kind some builds before it is compared, if a test says that it ends lighter |
| **Two roots 2 ticks apart** where one ladder does not have all start times | N4: 15.7 against 18.9 for other graphs with two roots, then as near to PL13 as the record | [two_roots.py](../flyers/WIP/experiments/whole_20261227/two_roots.py) | `Space.design` only ever makes one root |
| **Which of two flyers with one block too many is better**: 11 10 10 is nearer to PL9 than 11 10 10 10 10, the level is the same | used as a tie-break only | `then` in evolve.py | `next_step.level`, after a test that the score gets better by it |

## Useful for any flyer, but only in the folder of an experiment

| tool | says |
| --- | --- |
| [root_alone.py](../flyers/WIP/experiments/whole_20261227/root_alone.py) | can this segment be so light at all, if its partners may weigh anything? Exact, in seconds. Belongs into `tools/exact_layout.py` |
| [cores.py](../flyers/WIP/experiments/whole_20261227/cores.py) | are two flyers the same design? Names the loop that is left without ladders and forks. The builds database could store it, and `breed.py` could then keep away from designs that it knows |
| [who.py](../flyers/WIP/experiments/whole_20261227/who.py) | per segment: load, glue, partners. Much the same as `tools/riders.py`: put them together |

## Tested, no gain, but the code still does it

| finding | where |
| --- | --- |
| The best of 3 first layouts by the formula is no better than any one (-0.04 +- 0.05) | `LAYOUTS` in `build/points.rs`: one is enough, if that holds for large graphs too |
| The squeezer `glue` is worth 0.01 +- 0.05 and 0.07 +- 0.04, with 4% of the placements | `build/squeeze.rs`: one squeezer less, if it holds in the builder of now |

## Known gaps

| gap | where |
| --- | --- |
| An observer or rod right in front of a piston, facing it, counts as power for it; in the game it is not. The builder never places one like that | `physics.rs`, [hand_graphs notes](../flyers/WIP/experiments/hand_graphs_20261224/NOTES.md) |
| The estimate calls a root that shares its pushes out over two segments lighter than the PL14 record; built, such flyers are 0.2 to 1.7 PL heavier. It also does not know that a second segment beside the root saves that its power block | `estimate.rs`, [special front](../flyers/WIP/experiments/special_front_20261228/NOTES.md) |
| The estimate says the same whatever kinds of blocks are allowed; without observers flyers are up to 6.6 PL heavier | `estimate.rs`, [strange tasks](../flyers/WIP/experiments/strange_tasks_20261225/NOTES.md) |
| **Tricks that the builder cannot do yet**: observers that go along with different segments in turn (redstone blocks can), pistons that only such a block can power, and both in symmetric flyers. The other tricks are in since 30 December | `plan.rs`, `build/shared.rs`; [notes](../flyers/WIP/experiments/builder_tricks_20261230/NOTES.md), 1 |
| `explore --same` finds nothing lighter from some starts, where `build --from` does so at once (PL22 to PL16) | [builder tricks](../flyers/WIP/experiments/builder_tricks_20261230/NOTES.md) |
| Letting go of the connecting glue of several segments at once was never tested to the end | branch `lab-glue`, [review](../flyers/WIP/experiments/builder_lab_20261225/REVIEW.md) 1.1 |
| `exact_layout.py --any-graph` takes minutes to set up a question where nearly every tick has a move (3.08 bps, which has one segment of PL18 left on the way to PL17), also without that option | [one of two](../flyers/WIP/experiments/one_of_two_20261231/NOTES.md) |
| **Planning some mixed rhythms of 28 ticks and more takes minutes, several GB or overflows the stack** (9 moves in 31 ticks, 12 and 13 in 34), others as long take seconds. All of it is one search: a pull by a piston that fires once in such a cycle, with observers allowed, where it may or may not go along with many moves (`Choice::Either`), so it can be in many places at once. That the last possible power is gone is not why (tested). Next idea: remember sets of places, glue and needs from which nothing was found | `Search::choose` in `behaviours.rs`; [weird timings](../flyers/WIP/experiments/weird_timings_20270101/REPORT.md) |
| `breed.py` cannot begin from nothing at speeds where pistons fire twice, such as 7 moves in 22 ticks: the estimate can since 2 January, but the designs and changes of `graphs.Space` only know pistons that fire once. With flyers of `free.py` to start from it works | `options` in `schedule.rs`, `Space` in `tools/graphs.py`; same report |
| `free.py` (only start times are given, the builder picks who moves whom) finds flyers at any timing without an estimate, but is 2 PL or more heavier than the graph search | [free.py](../flyers/WIP/experiments/weird_timings_20270101/free.py), could give `breed.py` its first graphs |
| Planning is still the largest use of memory for large graphs at odd cycles (1.7 GB for 32 segments, measured before spots shared their equal lists on 2 January 2027; that took 1.2 to 0.7 GB for 15 segments). What is left: the glue sets of the parts before they are put together | `plan.rs` |
| **The estimate ranks hardly at all among the graphs that it likes best**, and says nearly nothing about small changes of a good graph, but `breed.py` chooses copies and designs by it alone. Choose between near equals by short builds instead? | `make`, `paper` in `tools/breed.py`; [notes](../flyers/WIP/experiments/why_wrong_20270102/NOTES.md) |
| **The estimate takes any amount of memory for very long words** (`three_segments_490`, 100 moves in 204 ticks: 42 GB and not done). The rest of the bank was not checked | `ways.rs`, `schedule.rs`; [notes](../flyers/WIP/experiments/estimate_timings_20270102/NOTES.md) |
