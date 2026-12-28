# Findings that still have to be applied

A finding is only done when the shared tools use it, or when the notes say why not ([CLAUDE.md](../CLAUDE.md)). This list came from going through all notes since 16 December against the code (28 December 2026).
Take a row out when it is applied and tested, or when a test says no (then write that into the notes that it came from). Put new ones in at once.

## Helped in tests, but no shared tool has it

| finding | how much | where it is now | where it belongs |
| --- | --- | --- | --- |
| **Twins**: designs of 2, 3, 4 or 6 equal ladders around each other, each some ticks later, and changes that change all of them alike | N4 from nothing: 14.9 after 3 minutes with 12 segments, `breed.py` alone about 15.8 after 6 | [copies.py](../flyers/WIP/experiments/weird_20261228/copies.py), a `graphs.Space` with other designs and children | `Space.design` and `Space.child` in `tools/graphs.py`, after a fair race at all speeds |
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
