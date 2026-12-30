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
| **A good back melts**: a flyer whose back is good and whose front is new loses the back at the usual start heat | given 9 of 21 segments of the PL14 flyer: 14.67, nearly cold 14.00, nailed down 13.90 | [why_not_enough](../flyers/WIP/experiments/why_not_enough_20261229/NOTES.md), 26 | `Builder::heat` for a known flyer, 0.03 instead of 2 / segments (about 0.1). From ordinary flyers it is as good or better: -0.087 +- 0.044 and with new ones -0.055 +- 0.034, with 4 times the steps -0.098 +- 0.057 (17 graphs of 10 segments and more). For 14 small flyers 0.6 / segments is no gain (+0.034 +- 0.045), for some of 4 to 6 segments worse: so it needs a rule that depends on the size |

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
| `burden` calls a root that shares its pushes out over two segments lighter than the PL14 record; built, such flyers are 0.2 to 1.7 PL heavier. It also does not know that a second segment beside the root saves that its power block | `estimate.rs`, [special front](../flyers/WIP/experiments/special_front_20261228/NOTES.md) |
| The estimate says the same whatever kinds of blocks are allowed; without observers flyers are up to 6.6 PL heavier | `estimate.rs`, [strange tasks](../flyers/WIP/experiments/strange_tasks_20261225/NOTES.md) |
| **Tricks that the builder cannot do** and that nobody measured: a redstone block or observer that goes along with different segments in turn; a stroke that goes through another pusher. Measured without gain on small graphs: power through the glue of any segment (twice, 1.5 to 2.9 times as slow), pistons back to back, loose power blocks, more materials ([lab-tricks](../flyers/WIP/experiments/builder_lab_20261225/NOTES_lab-tricks.md)). Leaving a rule out says where there is most to win: power at the wrong time, and room for pistons | `physics.rs`, `ways.rs`, `build/`; [notes](../flyers/WIP/experiments/weight_forward_20261229/NOTES.md), 2 and 9 |
| `explore --same` finds nothing lighter from some starts, where `build --from` does so at once (PL22 to PL16) | [builder tricks](../flyers/WIP/experiments/builder_tricks_20261230/NOTES.md) |
| Letting go of the connecting glue of several segments at once was never tested to the end | branch `lab-glue`, [review](../flyers/WIP/experiments/builder_lab_20261225/REVIEW.md) 1.1 |
