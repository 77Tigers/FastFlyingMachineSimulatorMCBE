# n4_15  Unit A: mmwmmw plate clamped by two towers (N4)   STATUS: PASS both orders, 80/80 each
Own design (not reference-derived), flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitA.py.
Plate P (class 0, word wmmwmm here; 7 cells: core column RB,G,G,G,RB + one contact on each side) is moved by two
rigid push-then-pull clamps: tower TA (mwwmmm, window 1,2) holds a pusher behind P's +y contact and a sticky 4
ahead in the same lane, both fired at slot 1 (push at 1, pull at 2); tower TB (mmmmww) does the same in lane -y at
slot 4.  P's two core RBs power all four pistons, each only in its fire slot (relative offsets 0,1,2,1,1,1).
P rests in the slot after each pull, so nothing races.  2-fold symmetric (rot180 about the core, +3 slots).
Ports: TA_in, TB_in prescribed (5-cell rods carrying the pistons, caps 8); P_out natural.
Endogenous loads: P 7-8 (plate cells + its contact pushes).  Needs one tower of each window parity: the even-window
engines (screw6, mixed_screw, hill_climb) cannot drive it (see the closure analysis in NOTES.md of the experiment).
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitA.py --samples
