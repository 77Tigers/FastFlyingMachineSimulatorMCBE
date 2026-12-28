# Findings that still have to be applied

A finding is only done when the shared tools use it, or when the notes say why not ([CLAUDE.md](../CLAUDE.md)). This list came from going through all notes since 16 December against the code (28 December 2026).
Take a row out when it is applied and tested, or when a test says no (then write that into the notes that it came from). Put new ones in at once.

## Helped in tests, but no shared tool has it

| finding | how much | where it is now | where it belongs |
| --- | --- | --- | --- |
| **Go on with the old blocks when the graph changes a little**, with some heat, in place of a new build | the lightest N4 flyer (24 segments, 7 blocks too many for PL13) came from it in 4 minutes; 2 to 3 s per step | [evolve.py](../flyers/WIP/experiments/whole_20261227/evolve.py), with a test builder (`lab`, branch `test-builder-unstuck`) that is not in the project | a kind of step in `tools/breed.py` with its own numbers in `next_step.py`; heat for a given flyer in `graph-construct build --from` |
| **Moving everything in front of a place by one block** (`shift`), and turning it | chains of 24: N4 PL 12.9 -> 12.1, N3 17 -> 10 blocks too many. 12 to 35 segments with short chains: nothing (+0.06 +- 0.06) | [unstuck notes](../flyers/WIP/experiments/unstuck_20261227/NOTES.md), 6c to 6j; same branch | a squeezer that only gets turns where there are long chains |
| **What the 30 best graphs at three speeds have in common**: one root, one segment with an odd word right beside it, the root pushes two, one more split close to it | all 30 | [pulled_roots notes](../flyers/WIP/experiments/pulled_roots_20261226/NOTES.md), 12:05 | `Space.tree` in `tools/graphs.py` makes splits and odd words anywhere |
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
| The estimate says the same whatever kinds of blocks are allowed; without observers flyers are up to 6.6 PL heavier | `estimate.rs`, [strange tasks](../flyers/WIP/experiments/strange_tasks_20261225/NOTES.md) |
| Letting go of the connecting glue of several segments at once was never tested to the end | branch `lab-glue`, [review](../flyers/WIP/experiments/builder_lab_20261225/REVIEW.md) 1.1 |
| Arrows that make the timing odd are marked on the page: a prototype that waits for the user | branch `arrow-hints` |
