# n4_22  Unit A4: Unit A (n4_15) with a 4-cell plate, endogenous load 4 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitA4.py (+ run_unitA4.py).  Same job as n4_15:
plate P (class 0, wmmwmm) moved by the push-then-pull clamps of towers TA (window 1,2) and TB (window 4,5).
The plate keeps only its two contacts, the core cell joining them and the pushers' RB (4 cells).
The stickies' RB and the two core glue cells are gone: with them, the core glue next to the sticky lanes made P
carry its own stickies (+1 rider).  Each sticky is powered instead by a prescribed power body (RB + one glue anchor).
- PA (wmwmmm) powers TA's sticky and PB (mmmwmw) powers TB's.
- Relative to the plate's contact, their RBs sit 3,3,2,3,3,3 ahead from the fire slot on, so they meet the sticky
  (3,2,1,2,2,2) only when it fires.
- Search over all 15 four-move words: no single word serves both stickies except the plate's own (a static RB), so
  the power needs two bodies.  Pulls take third-party power safely; pushes do not (third-party RB drag).
Ports: TA_in, TB_in prescribed (5-cell rods carrying the pistons, caps 8), PA_in, PB_in prescribed power (caps 2);
P_out natural.  Loads (checker): P 4 cells + 0 riders in every move, i.e. every endogenous push / pull moves 4 blocks
(n4_15: 7-8); towers 7, power bodies 2.
Rebuild: python run_unitA4.py --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)
