# n4_20  Unit L: two SAME-class mmwmmw plates that pull each other - a two-body mmwmmw loop (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: unitL2.py (anchors + 2-fold tied routing with
tools/spacetime_route.py), unitL_sol22.json (the answer), run_unitL.py (export); unitL.py is the hand draft.
First extension in which two mmwmmw bodies drive each other (n4_16/17: P drives Q, never back).  Slot lemma (NOTES):
a plate resting at r, r+3 can push only class r-1 and pull class r-1 or its own class, so a mutual pair must be one
class.  X and Y both rest 0,3 (word wmmwmm):
  slot 1 / 4: hopper pulls - hX0 / hX3 ride X and pull Y, hY0 / hY3 ride Y and pull X (fired at the rest slots 0 / 3,
              so each plate is the last carrier of its own hoppers);
  slot 2 / 5: tower pulls - one sticky per plate on T1 (window 1,2, fired 1) and on T4 (window 4,5, fired 4).
At slot 3 / 0 both plates rest, so the towers carry the hoppers (T4 the f0 pair, T1 the f3 pair) and power them
(an f0 hopper sees a unique offset only against the window-4,5 tower: T4's RB; f3: T1's RB).  A tower that carries
a hopper at r+3 always touches the victim's pulled cell at r, so the towers are honey and both plates slime (X and Y
never touch).  2-fold symmetric: state(t+3) = R(state(t)) + 2x with R = rot180 about the x axis; X <-> Y, T4 <-> T1.
Ports: T1_in (mwwmmm), T4_in (mmmmww) prescribed (1 glue + 1 RB + 1 carry cell, 2 stickies each, caps 7);
X_out, Y_out natural.  Loads (checker): X, Y 19 cells + 2-3 riders = 21-22, towers 3 + 2-4; sim whole max action 20
(before_natural) / 22 (after_natural).  A mechanism proof, not a load record: as the back of a flyer each tower would
be an engine rear host taking 2 stickies + RB + carry cell.
Rebuild: python run_unitL.py unitL_sol22.json out_unitL 22 --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)
