# n4_30  n4_27 with tower-word power bodies: six mmwmmw ring bodies at load 18, stickies powered by mmmmww-class front bodies (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontsingle_t.py (+ run_fs1.py).
Same ring as n4_27: the PL19 ring without its six front RBs (12 cells per body, every carrier and pad kept).
Twelve 2-cell front bodies (an RB beside one sticky's base side at its fire slot + one glue cell) power the 12
stickies.  Unlike n4_27 they are all tower words (mmmmww class), one word per 2-fold sticky pair:
X0Pb/X3Pb wmmmmw, X1Pb/X4Pb wwmmmm, X2Qb/X5Qb mmmmww, X0Qb/X3Qb mmwwmm, X1Qb/X4Qb mmmwwm, X2Pb/X5Pb mwwmmm.
The positions are 2-fold symmetric (found by backtracking over every checker-clean option per sticky; a greedy
choice fails because the X1Pb and X2Qb power blocks interfere).
Ports: the 12 front bodies are prescribed inputs (caps 4); the six ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18; fails at 17 (0/80, movement failure at tick 2).
Why: tower bodies are the only ones that carry a piston alone, so this is the interface a tower front engine would
drive.  It needs all six tower words, each twice, whereas every 3.333 engine we have uses even windows only
(NOTES 12-10 05:09-05:22).
Open: a closed flyer needs a tower engine whose rear bodies hold these 12 RBs at load <= 18.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python frontsingle_t.py x --opts 0 && python frontsingle_t.py x --opts 1 && python frontsingle_t.py fs_t.pkl && python run_fs1.py 18 --pkl fs_t.pkl --tag fst --samples
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python frontsingle_t.py x --opts 0 && python frontsingle_t.py x --opts 1 && python frontsingle_t.py fs_t.pkl && python run_fs1.py 18 --pkl fs_t.pkl --tag fst --samples
