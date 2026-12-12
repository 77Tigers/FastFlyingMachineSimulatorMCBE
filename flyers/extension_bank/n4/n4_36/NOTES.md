# n4_36  PL19 6-ring at load 18 with a front of one tower parity only (mwwmmm, mmmwwm, wmmmmw) (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/hyb6.py (DROP=X0), hring/run_fs1.py.
Why: on the 6-ring (the only ring type whose symmetry centre can match mixed_screw_pl15's) neither tower parity can
power every sticky (even: all but X0Pb; odd: all but X2Qb; tfront/pow2_env.py).  So mix the two ways to reach 18:
X0 / X3 drop their front RB (12 cells + 6 riders), X1, X2, X4, X5 shed a front pad and relink with one cell
(relbase.py a: 13 cells + 5 riders).  Every remaining duty then takes odd towers:
X0Qb carry @0 mwwmmm H (1,-1,2); X1Qb carry @1 mmmwwm S (1,1,3); X0Pb carry @3 (and X1Pb @4) mwwmmm S (2,2,1);
X0Pb power: wmmmmw S RB (4,1,1) + glue; X0Qb power: mwwmmm S observer (3,-1,2) + glue; each with its 2-fold image
((x,y,z) -> (x,5-y,2-z), slime <-> honey): 10 front bodies, 14 cells.
Ports: the front bodies are prescribed inputs (caps 18); the six ring bodies are natural outputs.
Loads: ring 18; fails at 17 (push limit exceeded at tick 2).
Open: the X0Pb carrier cell (2,2,1) is enclosed (s1t/open6.py: no free path; the same cell as n4_32's), so this
front cannot be joined to an engine as built.  The other variant (DROP=X0,X1: X1 drops its RB too) has a clash
between X1Pb's only carrier (mwwmmm H) and its only power bodies (wmmmmw observer); relbase.py b's X2 shed leaves
X2Qb uncarriable.  The other front bodies are open (3-9 steps to x >= 8).
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && DROP=X0 python hyb6.py hyb6b.pkl && cd ../hring && python run_fs1.py 18 --pkl ../s1t/hyb6b.pkl --tag hyb6b --cap 18 --samples
