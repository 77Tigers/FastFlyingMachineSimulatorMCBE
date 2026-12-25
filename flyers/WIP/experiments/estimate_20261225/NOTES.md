# Does the estimate know what pushes and pulls cost? (2026-12-25)

The question came from comparing 2, 3 and 4 pistons at a segment, and pistons that several segments share. Three sets of graphs, each built, with the estimate of now:

- `random.jsonl`: the 359 random graphs of `../estimate_20261222` that were built (one build each).
- `bank.jsonl`: 100 graphs of flyers in the bank, built anew from their timing (one build each).
- `tonight.jsonl`: 49 graphs at 3.33 bps of `../five_directions_20261224` (loops, chains, helixes), the middle PL of several builds.

The estimate chose the timing again after the change; in 2 of the 508 graphs it is not the one that was built.

## What was wrong

**Several pulls by one segment were as dear as pulls by several segments.** A pull that acts behind every push needs a block of its own, and the estimate counted one per piston. But pistons of one link stand side by side, so one arm serves them.
It counts one per link now (`Measure::apart`). Rms in PL, fitted on the random graphs only, so the others are unseen:

| rule | random, cycles left out | bank | tonight | tonight, rank |
| --- | --- | --- | --- | --- |
| before | 1.18 | 1.87 | 1.65 | 0.61 |
| **a: one block per link** | 1.18 | 1.80 | 1.58 | 0.65 |
| b: no side arm if each puller pulls twice or more | 1.18 | 1.76 | 1.66 | 0.59 |
| c: one more block per further puller | 1.21 | 1.88 | 1.63 | 0.62 |
| a and b | 1.20 | 1.74 | 1.62 | 0.59 |

Gain in squared error with the numbers fitted on all but a fifth (90 % of the resamples): a on the bank 0.18 (0.01 to 0.38), tonight 0.18 (0.01 to 0.45), random -0.01 (-0.06 to 0.03). b helps the bank (0.36) and leans the wrong way on the other two,
so it stays out.

**The numbers in `expected` were fitted on random graphs only**, which have few pulls. With all three sets: 0.56 x the heaviest + 0.46 x the mean + 0.40 x the mean extra length + 0.71 (were 0.68, 0.35, 0.25, 0.87).
Together the error on the bank goes from 1.87 to 1.72 (left out of the fit).

## What got no term

**Pushes that are not pulled back.** A term for them seemed to help (tonight's graphs, rank 0.69 -> 0.76), but fitted on everything the gain is within the noise (0.75 -> 0.76, 90 %: -0.001 to 0.046). `Measure::extras` and the reach already hold most of it.

## Open

At 3.33 bps the error is still 1.7 PL, and two builds of one graph differ by 0.9. The estimate also still does not see that a chain that pulls a whole loop is cheaper per segment than one chain for each (16.2 against 18.1 built).
