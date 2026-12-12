# n4_25  Unit H2: Unit H with observer-powered pushers; no mmmmww body, every load <= 10 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitH2.py (+ run_unitH2.py).  Same bodies and lanes as
n4_24, with one change: the pushers are fired by an observer on each helper instead of the plate's RB.
- H1 (mwmmmw) moves at 0, 2, 3, 4, so its observer pulses at 1, 3, 4, 5.  Its offset to the lane-A pusher is 0 only
  at slot 1, the fire slot.  One observer beside the lane (z = 1), facing the pusher and held by one honey cell,
  fires it then and only then.
- H2 (mmwmwm) does the same for lane B (2-fold image).
- The plate's K@-1 becomes glue, so K ext joins the core and n4_24's 3-cell bridge goes.  Plate: 2 contacts + 5 core
  glue + the stickies' RB = 8 cells.
Ports: H1_in, H2_in prescribed (6-cell rod + glue + observer, caps 10); P_out natural.
Loads (checker): plate 8 + 2 riders = 10 in every move; helpers 8-10.  2-fold symmetric.
Compare n4_15 (Unit A): plate 7-8 and towers 8, but its towers are mmmmww bodies.
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitH2.py --samples
