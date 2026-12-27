title: What happens in one tick
kind: leaf

Every tick has two halves:

1. **Power.** For every piston, the game looks whether it is powered, with all blocks as they are at that moment.
2. **Pistons.** One after the other they act: fire, retract or finish a move.

Power is not looked at again during the second half. So whatever a piston moves in this tick can only power something in a later one.

A block that starts to move is on its way for 2 ticks. During that time it gives no power, gets none, and nothing else can move it.
