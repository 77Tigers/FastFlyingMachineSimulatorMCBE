# n4_38  n4_37 with its 40 front bodies merged into 16: one body per tower word and material per quarter (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/tfront/merge12.py on n4_37's s1t/s12both.pkl.
Ring: as n4_37 (rot90 12-ring, pad shed + relink + front RB dropped: 12 cells + <= 5 riders = 17).
Front: per quarter four bodies, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey):
 T2 (mmwwmm) S, 13 cells: both Qb carriers + X0Qb RB + X1Qb observer, joined by 7 glue cells;
 T0 (wwmmmm) S, 16 cells: X0Pb carrier + X1Pb RB + X2Pb observer, joined by 11 glue cells;
 T0 H, 1 cell: X1Pb carrier;  T4 (mmmmww) S, 16 cells: X0Pb observer + X2Qb RB, joined by 12 glue cells.
Joins are A* glue paths with their rot90 images that add no checker error and keep off every ring piston.
Two simulator facts the checker lacks (tools/spacetime_trace.py): only glue sticks, so a path that reaches a
body's RB joins nothing (the RB is pushed along, the glue behind it stays); and glue next to a ring piston sticks to it.
Ports: the 16 front bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring 17; fails at 16 (push limit exceeded at tick 2).
All four quarter bodies are open to the front with their rot90 images (tfront/open12.py, PKL=../s1t/m12c.pkl):
7-9 glue steps from their first glue cell to x >= 9.
Open: one body per word and material (6 bodies): the T2 quarters join through the front (stalks to x >= 8,
--full --via 8), the T4 quarters did not within 5 s; and a drive for these bodies.
Rebuild: (n4_37's rebuild up to s12both.pkl) && cd flyers/WIP/experiments/mmwmmw_ext_20261208/tfront && python merge12.py ../s1t/m12c.pkl && cd ../hring && python run_fs1.py 17 --pkl ../s1t/m12c.pkl --tag m12c --cap 18 --samples
