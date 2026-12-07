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
