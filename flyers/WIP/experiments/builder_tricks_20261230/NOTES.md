# Eight new tricks for the builder (30 December 2026)

Goal: flyers that could not be built before. Slower is fine, better only after long builds is fine too. A trick stays if everything that it builds
really flies. Measured with `../weight_forward_20261229/versus.py` (same graphs, seeds and steps; new - old in PL with a fraction).

## 1. Power through glue of any segment

Before: an observer or lightning rod of A could power a piston through glue of B only if B brings that piston. Now B may be any segment.

The first try (29 December) left some graphs without a flyer. Three causes, each repaired:

- Most of the new places do not work: the glue of B would drag the observer of A away at some other moment. The builder found them cheap, tried them first
  and failed each time. Now it knows on which sides such an observer can be (`Builder::sides`), which depends on whether one stroke moves both segments.
- "A longer row of redstone blocks before a pusher only if nothing else works" counted such maybe-power as working.
- Moves were shared out so that no piston with power was left for some of them. That failed at once without costing a step, so the builder never stopped.

One flag (`rich`) meant two things: look at power through other glue, and choose pistons that shove. Now it only means shoving (`shoving`).

24 graphs per speed, 3000 steps, 2 seeds: 3.33 bps +0.10 +- 0.11, 3 bps -0.06 +- 0.07, 2.5 bps -0.05 +- 0.06, no failures. Time x1.5, x1.6, x4.7.
