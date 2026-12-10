# n4_33  PL19 12-ring that keeps both RBs, at load 18: sixteen 1-cell front carriers of two even tower words (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relink_env.py, relbase12.py, sym12.py, encl_env.py).
Start: the banked rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer (13 cells = 11 glue + 2 RBs, <= 6 riders).
As n4_32 on the 6-ring: each body sheds one front cell that rides in both of its 6-rider slots and gets one relink
cell (class 0 bodies their own sticky carrier, classes 1 and 2 the S1 sticky pad): 13 cells, both RBs, all 48
pistons, worst 5 riders.  24 single-slot sticky carries are left open (u2 / u3).
Front: 16 one-cell bodies, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), only two words:
mmwwmm at (1,0,3) and (1,2,4) and images (Qb carries), wwmmmm at (2,2,1) and (2,4,2) and images (Pb carries).
Unlike n4_32 every carrier cell is open to the front: straight glue paths reach x = 9 (s1t/encl_env.py).
Ports: the 16 front cells are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 13 + <= 5 riders = 18; fails at 17 (push limit exceeded at tick 2).
Why: the interface for an even-tower front engine (the cheap 3.333 engines, mixed_screw PL15, are even towers).
Open: such an engine with T0 / T2 bodies reaching these 16 cells.  mixed_screw_pl15 as is does not: its nearest
right-word glue is 3-8 cells away at the closest clean offset (tfront/gap_rel.py), and even towers do not close
in the slot model (mixed_screw is self-timed).
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase12.py && python sym12.py s12.pkl && cd ../hring && python run_fs1.py 18 --pkl ../s1t/s12.pkl --tag sym12 --cap 18 --samples
