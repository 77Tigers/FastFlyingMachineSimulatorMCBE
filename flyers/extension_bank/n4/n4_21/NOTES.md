# n4_21  Unit L4: the same-class mmwmmw pair of n4_20 with the plates' power moved to two power towers   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: unitL4.py (anchors + tied routing),
unitL4_spec18.json (anchors: hand-made 10-cell plate core), unitL4_sol18.json (routed cells), run_unitL4.py (export).
Mechanism as n4_20 (X, Y rest 0,3; hopper pulls at 1 / 4, tower pulls at 2 / 5; T4 / T1 carry and power the
hoppers), but the four tower stickies are fired by observers instead of plate RBs: P1 (word mwwmmm, like T1) moves
in slot 3, so it pulses at 4, 5, 0, 1 with offsets (P1 - T4) -2, -1, 0, 0 - unique at T4's fire slot 4; one observer
per sticky, facing it from y = +-2 (an observer facing T4's glue would sit beside that glue in slot 3 while T4
moves).  P4 (word mmmmww) is P1's image and fires T1's stickies.  The plates keep only their contacts and hopper
carriers: 15 cells instead of 19.  Doing it with observers on T1 / T4 themselves fails: each tower would have to
reach both stickies of the other and the two honey towers' arms cross (NOTES).
2-fold symmetric: state(t+3) = R(state(t)) + 2x, X <-> Y, T4 <-> T1, P4 <-> P1.  Materials: plates slime, T4 / T1
honey, P4 / P1 slime (they touch T4 / T1, never the plates).
Ports: T1_in, T4_in (caps 7), P1_in, P4_in (2 observers + 9 glue, caps 11) prescribed; X_out, Y_out natural.
Loads (checker): X, Y 15 cells + 1-3 riders = 16-18 (n4_20: 22); sim whole max action 16 (before_natural) /
18 (after_natural).
Rebuild: ULSPEC="$(cat unitL4_spec18.json)" ULMAT4=S python run_unitL4.py unitL4_sol18.json out_unitL4 18 --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)
