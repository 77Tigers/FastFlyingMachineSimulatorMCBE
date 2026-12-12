# n4_29  PL10 ring: n4_26 (rear helpers) + n4_28 (front cut), mmwmmw ring bodies of 7-8 cells (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/build_v1.py + frontstrip2.py (+ run_fs1.py).
Start: n4_26 (hring/build_v1.py -> v1_s3.pkl): the PL19 ring with each body's K ext and S1 pusher pad removed and
eleven helpers of the wmwmmm class carrying the pushers at u2-u4 (ring 11 cells, load 15).
Then the n4_28 cut on top (hring/frontstrip2.py --base v1_s3.pkl): every ring body also loses all cells at x >= 2,
and 2-fold symmetric front bodies carry the 12 stickies at u2-u5 and power them.  As in n4_28, X2Qb / X5Qb at u5
is carried by a 1-cell body of the ring word wmmwmm (k_X3 / k_X0; no other word fits); no other helper has a
ring-class word (--noring), none is of the mmmmww class.
Ring: 7 cells (X0, X3) or 8 (the others), rear RB and all 24 pistons kept.  Helpers: 25 bodies, 41 connected
pieces (42 cells), all prescribed inputs (cap 6: in before_natural order h_X0Pa moves first and takes 6 blocks;
after_natural max 4); the six ring bodies are natural outputs.
Loads: ring bodies 7-8 + <= 2 riders = 10 (sim whole max action 10 both orders; fails at push limit 9).
Compare n4_28 (14), n4_26 (15), n4_27 (18) and the closed PL19 ring.
Open: a closed flyer needs the 41 helper pieces driven, behind and in front of the ring.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python build_v1.py && python frontstrip2.py fs3n.pkl --base v1_s3.pkl --keep 'X3:3,5,2' --detach --noring && python run_fs1.py 10 --pkl fs3n.pkl --tag fs3n --cap 6 --samples
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python build_v1.py && python frontstrip2.py fs3n.pkl --base v1_s3.pkl --keep 'X3:3,5,2' --detach --noring && python run_fs1.py 10 --pkl fs3n.pkl --tag fs3n --cap 6 --samples
