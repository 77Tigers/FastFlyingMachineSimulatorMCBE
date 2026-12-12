# n4_39  n4_37 with a light front: per quarter one power body per tower word (4-7 cells) + n4_33's four 1-cell carriers (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/tfront/ (powopts12.py, pick12.py --nocarriers, merge12.py).
Ring: as n4_37 (rot90 12-ring, pad shed + relink + front RB dropped: 12 cells + <= 5 riders = 17).
Front, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), 28 bodies, 76 cells:
 power, per quarter one body per word, the two power cells of that word placed next to each other
 (pick12.py: every clean option per sticky, Manhattan MST per word):
 T2 (mmwwmm) S 4 cells: X1Qb observer (3,1,3) + X0Qb RB (4,0,2) + glue (4,1,2), (4,1,3);
 T0 (wwmmmm) S 4 cells: X2Pb observer (4,5,2) + X1Pb RB (5,3,2) + glue (5,4,2), (5,5,2);
 T4 (mmmmww) S 7 cells: X0Pb observer (2,-5,5) + X2Qb RB (4,-3,7) + 5 glue;
 carriers: n4_33's 16 one-cell bodies (mmwwmm (1,0,3), (1,2,4); wwmmmm (2,2,1) S, (2,4,2) H; and images).
Ports: the 28 front bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring 17; fails at 16 (push limit exceeded at tick 2).
Power bodies open to the front with their rot90 images (tfront/open12.py, PKL=../s1t/pp12m.pkl): 5, 4, 7 steps to x >= 9.
Why: slot level (tools/slot_closure.py --given/--base/--cap, NOTES 10:53) lets T0 T2 T4 close against this ring at
3 riders per front move if the ring takes front hoppers in its heavy slots (ring 18).  Power bodies of 4-7 cells
leave room for that (4-7 + 3 <= 10); merging the carriers in as well costs 13-16 cells (n4_38): the carriers leave
the ring face only by 7-9 cell routes.
Open: drives for these 28 bodies (the carriers are the hard part: 16 one-cell bodies, each needing its own push).
Rebuild: (n4_37's rebuild up to s1t/s12norb.pkl) && cd flyers/WIP/experiments/mmwmmw_ext_20261208/tfront && rm -f powopts12.pkl && for s in X0Pb X0Qb X1Pb X1Qb X2Pb X2Qb; do python powopts12.py $s; done && python pick12.py ../s1t/pp12.pkl --nocarriers && PKL=../s1t/pp12.pkl python merge12.py ../s1t/pp12m.pkl --merge none && cd ../hring && python run_fs1.py 17 --pkl ../s1t/pp12m.pkl --tag pp12 --cap 18 --samples
