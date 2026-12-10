# n4_32  PL19 ring that keeps both RBs, at load 18: four 1-2 cell front carriers of two words (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relink.py, relbase.py, carry1.py --pkl, one.py, relhelp.py).
Start: the banked PL19 ring bank/pl19/push_pull_mmwmmw_tight6.flyer (13 cells = 11 glue + 2 RBs, up to 6 riders).
Each ring body sheds one front pad cell whose riders sit in both of its 6-rider slots, and gets one new glue cell
that relinks the part the pad held (s1t/relink.py; the pads alone are structural): still 13 cells, both RBs and
all 24 pistons kept, worst 5 riders.  X1 / X4 shed the S1 sticky pad (1,1,2) / (1,4,0), relinked by (1,2,2) /
(1,3,0); X2 / X5 (1,3,3) / (1,2,-1), relinked by (1,4,3) / (1,1,-1); X0 / X3 shed their own sticky carrier (2,0,1) /
(2,5,1), relinked by (1,0,0) / (1,5,2).  12 single-slot sticky carries are left open (u2 / u3 only):
X0Pb and X3Pb at slots 3, 4, X1Pb / X4Pb at 4, X0Qb / X3Qb at 0, 1, X1Qb / X4Qb at 1.
Front: mwmmmw one cell (1,2,1) slime / (1,3,1) honey carries X0Pb u2-u3 and X4Pb u2 (image: X3Pb, X1Pb);
mmwmwm two cells (1,-1,2) + (1,1,3) slime / images honey carry X0Qb u2-u3 and X1Qb u2.  No front power: the ring
powers itself as in PL19.  2-fold symmetric (x, 5-y, 2-z).
Ports: the front cells are prescribed inputs (6 pieces, caps 18, model loads 3-4); the six ring bodies are natural outputs.
Loads: ring bodies 13 + <= 5 riders = 18; fails at 17 (push limit exceeded at tick 2).
Compare n4_27 (front RBs moved to 12 front bodies) and n4_26 (helpers carry pushers, ring 11 cells, load 15).
Open: a closed flyer needs the two front words driven.  With exact single-cell carriers (tools/contact_plans.py
--cap) the ring's spare never helps and the front needs four words (K4, rider floor 5), as for n4_27.
And the X0Pb / X3Pb carriers are enclosed: every cell that carries X0Pb at slot 4 ((1,2,1) or (2,2,1), any word)
has no free neighbour beyond one more cell (s1t/encl.py), so no connected front body can hold it.  As built, n4_32
cannot be closed; another X0 / X3 shed would be needed, and their other sheds do not relink.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase.py a && python relhelp.py && cd ../hring && python run_fs1.py 18 --pkl ../s1t/rel_a.pkl --tag rel_a --cap 18 --samples
