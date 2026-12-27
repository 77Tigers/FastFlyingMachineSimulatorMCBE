title: N2 extensions
kind: leaf
introduces: extension, N2, N3

The second push comes from a second piston. It fires one slot later, so it is still busy when the back drives off, and stays behind:

::strip front mmww, back wwmm, piston 1 Fxmm, piston 2 mFxm | F: fires, x: busy, m: rides along.

In slot 4 it is free again, and the back takes it along. In the next slot the back waits, but the front moves, and carries it one block further. Now it is back in its first place, only two blocks further on, and fires.

So piston 2 is carried by the very segment that it pushes. We call this an **N2 extension**, for two pushes per cycle. N3 has three pistons and three pushes, and so on.

This flyer is two N2 extensions, each segment pushing the other. Every push moves 9 blocks of a segment and 2 pistons, just as chapter 1 says it must.

::flyer flyers/bank/pl11/human_hopping_pistons.flyer | 2.5 bps at PL11, with four pistons.
