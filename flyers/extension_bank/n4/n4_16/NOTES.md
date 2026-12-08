# n4_16  Unit AQ': two mmwmmw plates from two towers (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/aq2.py (+ aq2_route.py, run_aq2.py).
P (class 0) = Unit A (n4_15).  Q (class 2, rests 2,5) sits on top of P and is moved only by hopper stickies:
QB2 / QA2 (fired 0 / 3, pull at 1 / 4, Q's own RBs) ride on P's two contacts - P is the only body that can carry a
fire-0 hopper in slot 5 - and Q5 / Q2 (fired 5 / 2, pull at 0 / 3) are powered by P's two observers (P pulses at
2,3,5,0) and carried by Q and P.  Asymmetric.  Glue routed by tools/spacetime_route.py (optimal for its box).
Ports: T1_in, T4_in prescribed (caps 12); P_out, Q_out natural.
Endogenous loads are high: P 19 cells (22-23 with riders), Q 18 (20-22).  It is a mechanism proof (second plate
without any rigid host), not a load record.
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_aq2.py --samples
