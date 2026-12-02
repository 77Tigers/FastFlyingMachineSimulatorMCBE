# PQOUD skeleton in the real simulator, with injected power (2026-12-02)

`drive.py` runs the 5-block PL1 move-game skeleton (`../movegame/movegame.py PQOUD 4 4`, relaxed
rules) in the real Rust simulator at push limit 1. It ticks one tick at a time with
`fastflyer-sim SRC DST 1`, injecting power for each scheduled piston fire. Run it from the repo
root: `python flyers/WIP/experiments/pl1_constructor_20261202/skeleton/drive.py [PERIODS] [log]`.

- **Blocks** (plane z=0, x offset +2): P (plain, +X) at (0,1), Q (sticky, -X) at (2,2), U (sticky,
  +Y) at (1,1), D (sticky, -Y) at (0,3), and observer O at (3,3), facing +X so it powers nothing.
  An inert glass anchor at the origin stops save/load from renormalising coordinates.
- **Injection:** before a tick, a powered observer is placed at z=+1 above the piston, facing -Z,
  and removed after the tick.
- **Schedule:** the 13 actions run in order. A plain push or a sticky pull fires alone and runs
  until everything is idle again (4 ticks). Each sticky push (actions 4, 9, 12, 13) uses the
  "hold" drop: the next action's piston fires 2 ticks later, together with a second pulse that
  keeps the sticky extended one more tick. The sticky then retracts while its pushed block is
  firing (immovable) or already gone, so the pull fails.
- **Chains:** 4-5, 9-10 and 12-13-1', where 1' is action 1 of the next period.
- **Cost:** 44 ticks per period and 17 injected pulses per period (13 fires plus 4 holds).
  Per piston: P 3 fires, Q 4 fires and 1 hold, U 4 fires and 2 holds, D 2 fires and 1 hold.

**Result:** 20/20 runs pass, for seeds 0, 1, 2, 5, 42 and X/Z phases 0, 7, 8, 15, over 3 periods
(136 ticks). After every chain the z=0 layer equals the expected positions exactly, with all
pistons in state 0, not moving and not angry. Each period ends with the start shape shifted
+1 in X. Every run has the same chain timeline (`drive.py 3 log`).

**Failures found while building it** (both driver bugs, not simulator rules):
1. Save/load renormalised coordinates. Fixed with the anchor.
2. When the stream ended after action 13, D's sticky push had no follower to hold it, so D pulled
   P back. Fixed by appending action 1 of the next period.

**Scope:** the movement skeleton (arms, timing, update order, sticky drops) works in the real
simulator. Power is external: the machine does not yet power itself. O pulses once per period,
but 17 pulses are needed.
