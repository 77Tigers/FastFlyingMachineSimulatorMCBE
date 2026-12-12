# n4_19  Unit S: mmwmmw plate held by two SQUARE clamps; each tower is ONE glue cell (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitS.py (+ run_unitS.py).  Same job as n4_15 (plate P
rests 0,3; towers TA window 1,2 and TB window 4,5) with the tower cost moved into the plate.
Square clamp: tower glue cell h; pusher h-p and sticky h-s beside it at the same x (p, s orthogonal lateral units),
both fired in the tower's first rest slot (push, then pull the next slot); the plate's redstone block r = h-p-s
touches both pistons only at that slot (plate-tower offsets 0,1,2,1,1,1 from the fire slot).  TA is the rot180 image
of TB about the core line (+3 slots), so one plate RB powers all four pistons.
Plate (slot-4 frame): RB (0,0,0); pushed contacts (1,+-1,0) joined by (1,0,0); pulled contacts (-3,0,+-1) joined by
(-3,0,0); a 7-cell path round the piston lanes ((1,1,-1),(1,2,-1),(0..-3,2,-1),(-3,1,-1)), because glue next to a
piston lane drags the piston when the plate moves.
Ports: TA_in, TB_in prescribed (1 honey cell + 2 pistons each, caps 3); P_out natural.  Loads: plate 14 (no riders),
towers 3.  Why it matters: an engine body can host it with 1 extra cell + 2 riders; this clamp is what the banked
flyer bank/pl18/twin_screw_mmwmmw_tailplate.flyer uses (twin PL15 screws, rear host B11 + 1 stub cell).
Rebuild: python run_unitS.py --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)
