# n4_18  Unit W3: three mmwmmw plates behind the three even-window towers of a 3.333 screw (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/w3: w3.py (base: plates, clamps, rods; layout W3LAY),
w3j.py (module scan + load-estimate local search), w3seq.py / w3opt.py (body-by-body routing with rip-up),
ws12_1.py + ws12_1_sol.json (the answer), run_w3.py (export).
Why: every 3.333 mmmmww engine we have (screw6, openplus6, mixed_screw PL15/16/17) uses only the windows 0-1, 2-3, 4-5,
so n4_15..n4_17 (which need a window-1,2 tower) cannot be attached to them.  With even windows only, one or two plates
cannot be driven (a plate's last-carrier at f1 / f3 / f5 must itself be a plate), but all three classes together can:
  P (rests 1,4): clamp by W23 at f2, rigid pull f4 on W45, f5 hopper carried last by Q;
  Q (rests 2,5): clamp by W01 at f0, rigid pull f2 on W23, f3 hopper carried last by R;
  R (rests 0,3): clamp by W45 at f4, rigid pull f0 on W01, f1 hopper carried last by P.
Clamps are Unit A's push-then-pull pairs (pusher + sticky 4 apart in the host's lane, powered by the plate's RBs).
Ports: W01_in (wwmmmm), W23_in (mmwwmm), W45_in (mmmmww) prescribed, caps 18 / 7 / 20 = their model loads;
P_out, Q_out, R_out natural.
Loads (checker, cells + riders): P 17+3, Q 22, R 22, W01 18, W23 7 (5 cells), W45 20; sim whole max action 22 in
both orders.  Layout P (0,0) lane +y, Q (y 2, z 3) lane +z, R (y -2, z 2) lane -z; not symmetric (the three classes
are a 3-cycle, and 3-fold symmetry was avoided on purpose).
Rebuild: W3LAY='{"P": [[0,0],[1,0]], "Q": [[2,3],[0,1]], "R": [[-2,2],[0,-1]]}' python run_w3.py ws12_1 out_ws12_1 --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/w3/)
