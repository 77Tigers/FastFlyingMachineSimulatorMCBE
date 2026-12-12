# n4_34  n4_33 with the other tower phase: the PL19 12-ring at load 18 with sixteen 1-cell front carriers of mwwmmm / mmmwwm (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relbase12.py, carry1.py --words T1,T3,T5, sym12.py).
Ring: as n4_33 (the rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer, one shed + one relink cell per body:
13 cells, both RBs, all 48 pistons, worst 5 riders; 24 single-slot sticky carries left open).
Front: 16 one-cell bodies, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), two odd tower words:
mmmwwm (T3) at (1,0,3) S and (1,2,4) S and images (Qb carries), mwwmmm (T1) at (2,2,1) S and (2,4,2) H and images
(Pb carries).  Tower parity is relative to the engine's start phase (an engine started one slot later has the other
parity), so n4_33 and n4_34 are two phase choices of the same interface, at different cells.
Ports: the 16 front cells are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 13 + <= 5 riders = 18; fails at 17 (push limit exceeded at tick 2).
Why: a second set of carrier cells for the same engines.  slot_closure T1 T3 T5 alone does not close (T1@5, T3@1, T5@3 have no option), but with the ring words
M0 M1 M2 added it closes at 4 riders per move, ring bodies carrying the hoppers of those three moves.  So odd towers plus the
ring is the slot-level closure the 12-09 ruling wants (front and ring carry each other; no complete tower engine).
Open: the front itself.  One body per word and material would need 4 fingers spread over an 8 x 10 patch of the ring face
(about 20 glue cells), so the front must be many light bodies.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase12.py && python sym12.py s12odd.pkl --words mwwmmm,mmmwwm,wmmmmw && cd ../hring && python run_fs1.py 18 --pkl ../s1t/s12odd.pkl --tag sym12odd --cap 18 --samples
