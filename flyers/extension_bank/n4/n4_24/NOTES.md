# n4_24  Unit H: an mmwmmw plate driven with no mmmmww body (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitH.py (+ run_unitH.py).
Plate P (class 0, rests 0 and 3) has Unit A's lanes: in each lane a pusher sits 1 behind the contact and a sticky 3
ahead.  Lane A fires at 1, lane B at 4, all four powered by P's own two RBs.  The pistons are carried in two parts:
- by P itself at u3, u4: K ext 2 behind the contacts for the pushers, the core cell 2 ahead for the stickies;
- by a helper of the third four-move class at u2, u3 and u5.  H1 is mwmmmw (rests 1, 5) for lane A; H2 is mmwmwm
  (rests 2, 4), its 2-fold image, for lane B.
A helper meets each piston at two offsets (u2-u3 and u5), so it is a 6-cell honey rod beside the lane.  K ext is cut
off by the pushers' RB and hangs on a 3-cell bridge.
Why it matters: n4_15 / n4_22 need mmmmww towers (windows 1,2 and 4,5) to carry the pistons all the way.  Here the
plate carries them at u3-u4 itself, so the front only has to supply wmwmmm-class bodies.  That is the same split as a
ring body (owner + other carriers; ptp/FLOOR.md).
Ports: H1_in, H2_in prescribed (6-cell rods, caps 8); P_out natural.  Loads (checker): P 11 cells + 2 riders = 13 in
every move; helpers 6-8.  2-fold symmetric (+3 slots, y -> -y).
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitH.py --samples
