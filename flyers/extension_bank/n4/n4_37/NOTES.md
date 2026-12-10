# n4_37  The PL19 12-ring at ring load 17: both ways to reach 18 at once, with a front of even tower words only (wwmmmm, mmwwmm, mmmmww) (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relbase12.py, norb12.py, sym12.py) + tfront/pow12sym.py, hring/run_fs1.py.
Ring: the rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer.  Each body sheds one front pad and relinks with one
cell (relbase12, n4_33) AND drops its front redstone block (n4_35): 12 cells + <= 5 riders = 17.
Front, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), only the three even tower words of mixed_screw_pl15:
 carriers, 16 one-cell bodies: mmwwmm (T2) S at (1,0,3) and (1,2,4) (Qb carries @0, @1), wwmmmm (T0) S at (2,2,1)
 and H at (2,4,2) (Pb carries @3, @4), and images;
 power, 24 two-cell bodies (power cell + glue): X0Pb T4 observer, X0Qb T2 RB, X1Pb T0 RB, X1Qb T2 observer,
 X2Pb T0 observer, X2Qb T4 RB, and images.
Ports: the 40 front bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 17; fails at 16 (push limit exceeded at tick 2).
Every front body is open to the front with its rot90 images (tfront/open12.py; PKL=../s1t/s12both.pkl):
carriers 7-9 glue steps to x >= 9, power bodies 3-6.
Open: a front engine of T0 / T2 / T4 bodies carrying these 40 cells (the word set of mixed_screw_pl15, whose rot180
centre does not match the ring's rot90 centre).  Ring load 17 leaves the front 2 rider slots of slack below 19.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase12.py && python norb12.py && RING=relbase12_norb.pkl python sym12.py s12norb.pkl && cd ../tfront && RING=../s1t/s12norb.pkl python pow12sym.py ../s1t/s12both.pkl --words T0,T2,T4 && cd ../hring && python run_fs1.py 17 --pkl ../s1t/s12both.pkl --tag both12 --cap 18 --samples
