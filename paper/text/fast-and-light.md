title: Why speed costs push limit
kind: leaf
introduces: segment

Take a flyer at *v* blocks per second. Moving one block takes 2 ticks, so everything on it is moving for *v*/5 of the time. The pistons too, or they fall behind.

But a piston that fires cannot be moved for 4 ticks. It can only fire while it need not move, which leaves room for 10(1 - *v*/5)/4 shots per second.

Now take a **segment**: blocks that are glued together and move as one. It needs *v* pushes or pulls per second. Divide the two, and every segment needs at least

**2v / (5 - v) pistons.**

All of those have to be carried along, and each of them moves as often as a segment does. So this is also how many pistons an average push takes along, on top of the segment itself:

| speed | pistons per push |
|---|---|
| 2.5 bps | 2 |
| 3 bps | 3 |
| 3.33 bps | 4 |
| 3.75 bps | 6 |
| 4 bps | 8 |
| 4.5 bps | 18 |

At 3.33 bps and PL12, that leaves 8 blocks for the segment and its power. And 5 bps would take infinitely many pistons.
