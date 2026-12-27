title: Who can push whom
kind: leaf

From here on we count in slots, so the timings of chapter 2 become short:

- A **push** happens in the slot in which the piston fires.
- A **pull** happens one slot *later*, when it retracts. So a sticky piston has to fire one slot before the move that it makes.
- Either way the piston is busy for two slots, the one in which it fires and the next.

A piston that stays on its segment therefore needs two waits in a row there. With `mmww` that works for one shot per cycle, and one shot is one move:

::strip front mmww, back wwmm, piston Fxmm | The back waits in slots 1 and 2. Its piston uses them to push the front (F), is busy (x), and then rides along with the back.

But the front moves twice per cycle. Something else has to do the second push.
