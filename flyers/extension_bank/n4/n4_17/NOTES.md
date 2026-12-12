# n4_17  Unit AQ (symmetric): two mmwmmw plates from two towers, all loads <= 15 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: d6s.py (D6MODE=aq builder), aq3.py (module scans),
d6joint2.py (joint carrier CP-SAT), d6seq.py (body-by-body routing), d6pickaqa1.py + d6pickaqa1_sol.json (the answer),
run_aq3.py (export).  Same job as n4_16 at max load 15 instead of 23.
P (class 0) = Unit A (n4_15): clamped by T1 (push 1 / pull 2) and T4 (push 4 / pull 5), powered by P's core RBs.
Q (class 2, rests 2,5) sits 3 above P and is moved by four hopper stickies in two symmetric pairs:
  A0s fire 0 (pull Q at 1) powered by Q's own RB  <->  A0s' fire 3 (pull Q at 4);
  A5s fire 5 (pull Q at 0) powered by an observer on P (P pulses 2,3,5,0)  <->  A5s' fire 2 (pull Q at 3).
2-fold symmetric: (slot + 3, x + 2, y -> -y) maps P and Q to themselves and swaps the towers; every cell and
piston has its image.  All four bodies were routed with that symmetry tied; hopper carriers are shared between
the plates and the towers (towers carry 2-4 riders), which is what balances the loads.
Ports: T1_in, T4_in prescribed (honey 5-cell rods + 5 glue each, caps 14); P_out (slime), Q_out (honey) natural.
Loads (checker): P 13 cells (15 with riders), Q 11 (13-14), towers 10 (12-14); sim whole max action 14 (before_natural) / 15 (after_natural); tower input loads 11-14.
Rebuild: D6MATS='{"T4": "H"}' D6ROD=line TCAP=14 python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_aq3.py d6pickaqa1 out_aqa1 --samples  (run inside plates/)
