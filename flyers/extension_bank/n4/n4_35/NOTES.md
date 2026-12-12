# n4_35  n4_27's change on the rot90 12-ring: twelve mmwmmw ring bodies at load 18, 24 stickies powered by three even tower words (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/tfront/pow12sym.py (hring/run_fs1.py).
Ring: the banked rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer with its 12 front redstone blocks removed
(12 cells + <= 6 riders = 18; every carrier and pad kept).
Front: 24 two-cell bodies (power cell + one glue cell), rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey):
X0Pb T4 (mmmmww) observer, X0Qb T2 (mmwwmm) RB, X1Pb T0 (wwmmmm) RB, X1Qb T2 observer, X2Pb T0
observer, X2Qb T4 RB, and their images.  Only three words, all towers of one parity: the word set of
mixed_screw_pl15.  (On the 6-ring, n4_30 / n4_31, X0Pb needed T5.)
Ports: the 24 power bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18; fails at 17 (push limit exceeded at tick 2).
Every power body is open to the front: 3-6 glue steps to x >= 9 with its rot90 images (tfront/open12.py).
Open: a front engine of T0 / T2 / T4 bodies carrying these power cells.  mixed_screw_pl15 has exactly these words,
but its rot180 centre and the ring's differ by half a block in z, so no common symmetric placement exists.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/tfront && python pow12sym.py pow12.pkl && cd ../hring && python run_fs1.py 18 --pkl ../tfront/pow12.pkl --tag pow12 --cap 18 --samples
