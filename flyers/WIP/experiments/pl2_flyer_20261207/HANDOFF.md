# PL2 flyer: handoff (read with CHECKLIST.md)

Goal and stopping condition: see CHECKLIST.md. Deadline file `.claude/deadline`; extend it if not done.

## Working files
- `engine.py`: 5-piston, 9-block pack engine; with 4 injected pulses it reproduces itself +1 per
  period (20/20 seeds x phases). Open: supply the pulses from inside.
- `osc.py`: stationary PL2 self-firing shuttle (period 4): R pushes {g, W} out and pulls it back,
  W's home pulse hits T beside R. 20/20 identical traces. Shows the glued pack can re-fire its own
  pusher at PL2 (impossible at PL1).

## Sim facts used (formal/Formal/Sim.lean)
- A powered observer powers the piston it faces directly (any piston not facing it), and
  hard-powers a solid it faces; the solid powers adjacent stationary pistons not facing it.
- angry is cleared every tick for unpowered pistons: no free delay.
- Moved observer fires 2 ticks after the move. Push moves at fire time t; sticky pull at t+2.

## Comoving pulse theory (06:30, paper)
Everything advances 1 per L. Comoving c = x - t/L. A pulse travels:
- pack (pull): puller fired at (x, t) -> pistons fired at x-1 (sides of g) or x-2 (rear face)
  at t+4: backward, dc = -4/3 or -7/3 (L = 12).
- push-moved observer: pusher at (x, t) -> observer at x+2 (or +3 in a line) fires at t+2;
  reaches pistons roughly x+1 .. x+5: forward.
Consequences:
- A cycle of packs whose pullers are fired by packs is impossible (each step goes forward in c by
  >= 4/3 when traced backwards): the 3-pack L = 12 ring (12 pistons, fan-out exactly 4) fails;
  its x-equations P_i / P_{i+1}' are inconsistent (sum 7 != 0).
- 2-pack L = 8 ring: the inchworm rear P is pulled at the same tick as the pack that fired it
  (order race) - dead.
- So any loop needs forward (push-observer) steps and backward (pack) steps balancing in c.
- Counting: sum over bodies of (#pistons - 1) = 0; links [Q, P'] are +1, every pistonless body
  (pack, pushed observer body) is -1. Eye link [Q, O] (inchworm whose front is an observer) is 0.

## 07:10 more theory (paper) and one gadget check
- `rs_arrive.py` (20/20 identical): a piston pulled next to a stationary redstone block at t fires
  at t+2 and stays extended while the block stays. Level power rule: a piston powered by a
  redstone block / rod / rod-powered solid fires 2 ticks after the later of the two arrivals and
  retracts 1 tick after the source moves; a powered blocked piston stays angry and retries, so
  arm races converge instead of failing.
- Where sources can live at PL2 (X-only, every piston productive once per period):
  redstone / rods next to a piston of their own body power it forever, so every level source is in
  a pistonless body (-1 in the balance). Observers can also sit in balanced pushed lines
  [O, P] (O fires P 2 ticks later) and [Q, O] (eye link; O cannot fire its own Q: arm race).
- Rear layer: rear blocks only move by pulls; a rear +X pusher's power source must be in the rear
  layer (side cell) or be a rear solid hard-powered from x+1. A rear body holding a piston and a
  source would need 3 blocks, so the rear source is a pulled pistonless body: the pack. The engine's
  E chain is the cheapest way to bring its puller back to x+2 (4-piston engine: puller ends >= x+3).
- No-glue unit rows [P, Q, X] (RESEARCH_LOG idea): an eye at a+3 fires P's at a+3 or more, so
  Z-firing chains strictly advance in x: impossible without a pack (stronger than the triangle
  argument there).
- Engine needs, as events: Q_r at (t=4, x=2) needs a pusher at (t=2, x<=0) or a puller at
  (t=0, x=3); the pack only gives (t=0, x=0). Re-timed engine with P' at 2 (E pulled before the D
  push): Q_Pi cannot both fire at 8 and be dragged by E at 10; and g' next to P' forces
  d+2 <= p+2 < d+2. Dead.
- Rod in the pack: P_r stays powered until the pack moves, too late for Q_r. Dead (again).
