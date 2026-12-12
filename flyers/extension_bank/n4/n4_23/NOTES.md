# n4_23  Tight ring cell: one body of the PL19 push-then-pull mmwmmw ring (N4)   STATUS: PASS both orders, 80/80 each
Source: flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer at tick 0 (bodytrack ids).  Builder: ringcell/build.py.
Subject B14 (mmwmmw, rests 2 and 5; 11 slime + 2 redstone blocks) is moved only by its own four pistons, all
powered by its own RBs: pusher B11 at slot 0 then sticky B29 pulls at 1; pusher B9 at 3 then sticky B27 pulls at 4.
Each pusher sits 1 behind the shared contact and its sticky 3 ahead of it in the same lane.
Prescribed (cap 1 single-piston rides), standing in for the removed neighbours:
- B14's four pistons ride its successor B17 at slots 2 and 5, while B14 rests;
- the predecessor's pistons are kept as passengers: B5, B23 (wmmmmw) ride the removed B12 at slot 2, and B7, B25
  (mmwwmm) at slot 5.  Their slot-3 move is left natural: B12 and B14 move together then, and whichever moves first
  takes them;
- B12's two RBs are kept as prescribed power inputs (word mwmmwm, cap 1), so the passengers fire and are frozen as
  in the ring.  Without them B7 is not frozen at slot 3 and B14 drags it.
Loads (checker): S's pushes 17, pulls 19: 13 cells + 2-6 riders.  The 6-rider pulls are why the ring needs PL19
(ptp/FLOOR.md).  Same job as n4_13 (pull-twice body, 20 cells, loads 18-20) with a 13-cell body.
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/ringcell/build.py
