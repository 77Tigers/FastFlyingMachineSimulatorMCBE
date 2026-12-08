# mmwmmw extensions by hand (2026-12-08 evening, Opus; rule: every search <= 5 s)

Goal: low-PL mmwmmw back loop / chainable mmwmmw extension (3.333 bps).  Previous session (../mmwmmw_pl_20261208):
rider law (push-then-pull lifecycle = 4 riders per push, load = cells + 4), generic routers fail on connectivity.

## Findings
- **Neighbour-carrier ring**: give every body's 4 hoppers (Pa/Pb on lane L1, Qa/Qb on lane L2, push-then-pull) the
  carriers E = left neighbour X_{n-1} (slots f+2, f+3) and C = right neighbour X_{n+1} (f+4, f+5).  Classes fit
  (E = class v+2, C = class v+1) and both carriers have the opposite material to the victim, so same-material
  bodies (X_n, X_{n+2}) never need to come close.  Ring length 6 (2-fold) or 12 (4-fold).
- **Sticky power without an RB on the victim**: C rests exactly in the stickies' fire slots (v+1, v+4), so C's
  sticky pad sits beside Pb / Qb then.  An observer on E (E moved in the slot before) facing that pad hard-powers it
  in the fire slots only: either beside it in a lateral column or directly in front of it in the same column
  facing -x (gap pattern 1,2,1,1,2,1: pulses at f and f+3 hit the pad, the other two pulses hit an empty cell, and
  C never drags the observer).  Checker-clean (chain test).
- **Kit** (kit.py scan, per victim class): clean pad offsets per column.  10-cell bodies (core 4 = 2 contacts,
  connector, RB; E: 2 in-lane pusher pads + sticky pad + observer; C: pusher pad + sticky pad) give a 7-body
  screw chain with 0 checker errors and load 14-15 (= 10 + 4 riders + 1 foreign observer touch) - but the cells are
  not connected.
- Connecting is the problem: every carrier needs a pusher pad and a sticky pad 4 x-layers apart (Pa and Pb share a
  lane 4 apart), and E may not touch the victim's lanes at rel -2 / +2 (it moves in the fire slot: touches the
  unfired piston).  Shortest-path joins (join.py/amap.py) give 33-39-cell bodies.  Dead.
- Ring closure: a uniform screw (delay 1 slot, shift dx) never closes: 6 steps must drift exactly 4 (one cycle),
  so the average step drift is 2/3.  Rings need 3-body segments + corners (rot180: 6-ring, rot90: 12-ring).
- Braid (consecutive bodies' lanes side by side, contacts as pads): with dx=+3 a contact is the next body's E pusher
  pad and the previous body's C sticky pad (dx=-1: E sticky + C pusher).  The other two roles need pads 4-5
  layers from the owner's contact.  Checkerboard strip (lane pairs on a 2-row checkerboard): kits collide.
- Rear-sticky variant (sticky pulls a cell 4 behind the contact so Pa and Pb share x; one RB powers all four):
  carriers need one pad per lane pair, but the victim body must bridge 4 layers past its own pistons (+2 own
  riders): load = cells + 6, worse.

## Log
- 21:26 notes written; next: exact single-template model (screw images) with 5 s cap.
