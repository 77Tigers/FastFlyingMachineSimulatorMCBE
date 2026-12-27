title: Piston timings
kind: leaf
introduces: arm

Everything in this paper rests on this table:

| tick | the piston | the block |
|---|---|---|
| 0 | fires | starts to move |
| 1 | is out | arrives |
| 2 | retracts, if its power is gone | a sticky piston pulls it: starts to move back |
| 3 | comes back in | arrives |
| 4 | is free: can be moved, or fire again | |

::steps paper/scenes/piston.flyer; An observer has just seen something and will power the sticky piston.; The piston fires, and the slime starts to move.; The slime arrives. The arm is out.; The power is gone, so the piston retracts and takes the slime along.; The slime arrives, and the piston is in again.; Free: from now on something can move this piston, or it can fire again. | Click through the ticks.

- From tick 0 to 3 **nothing can move the piston**.
- If it still has power at tick 2, it stays out, and everything after that happens that much later.
- A power source that starts to move at tick 0 can fire a piston at tick 2, not before.
