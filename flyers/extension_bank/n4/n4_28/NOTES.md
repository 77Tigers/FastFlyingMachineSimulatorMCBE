# n4_28  PL14 ring: six mmwmmw ring bodies cut to their rear half (9-10 cells), all front duties on prescribed front bodies (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontstrip2.py (+ run_fs1.py).
Start: the banked PL19 ring bank/pl19/push_pull_mmwmmw_tight6.flyer (13 cells per body, up to 6 riders).
Every ring body loses all its cells at x >= 2 (its own sticky carrier K@+2, the successor's sticky pads S1, S2 and
its front RB): 9 cells (X0, X3, which had 4 such cells) or 10 cells (the others had 3), rear RB kept.
The ring keeps all 24 pistons and their fire slots.  The 12 stickies lose their carriers at u2..u5 and their power.
Front bodies take both duties, 2-fold symmetric (X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z), slime <-> honey):
per sticky a 1-cell body of word rot(wmwmmm) where it fits, then single cells on helpers or new 1-cell bodies for
the slots still missing, then RBs on helpers for power.  One slot (X2Qb / X5Qb at u5) has only one free carrier,
the ring cell X3 (3,5,2) / X0 (3,0,0), which cannot stay on the ring (it is cut off from the rest of the body);
it is a 1-cell front body k_X3 / k_X0 of the ring's own word wmmwmm (no other word fits there).
Front words: mmmwmw x2, mmwmwm x4, mwmwmm x2, wmmmwm x2, mwmmmw x2, wmmwmm x2 (no mmmmww class).
Ports: the front bodies split into 30 connected pieces (lone RBs are their own pieces; 30 cells), all prescribed
inputs (caps 4); the six ring bodies are natural outputs.
Loads: ring bodies 9-10 + <= 4 riders = 14 (sim passes at push limit 14, fails at 13: push limit exceeded).
Compare n4_27 (ring 12 cells, load 18) and the closed PL19 ring.
Open: a closed flyer needs the 30 front pieces driven (a front engine; the front is empty here).
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontstrip2.py fs2.pkl --keep 'X3:3,5,2' --detach && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_fs1.py 14 --pkl fs2.pkl --tag fs2k --samples
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontstrip2.py fs2.pkl --keep 'X3:3,5,2' --detach && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_fs1.py 14 --pkl fs2.pkl --tag fs2k --samples
