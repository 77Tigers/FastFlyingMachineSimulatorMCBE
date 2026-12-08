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

## Exact single-template model (tmodel.py, 21:30-22:10)
- `tmodel.py`: one template body, every other body a screw image.  Glue variables in a box (kit +- 2), single-cell
  effects from the checker (allowed map, ~1.5 s), geometric pair conflicts between template cells across images
  (overlap, same-material contact, a moving cell entering another body's cell), flow connectivity from the core,
  minimise cells; verified with the full checker (lazy no-goods; never needed).  One run <= 5 s.
- Neighbour ring (E = X_{n-1}, C = X_{n+1}), 10-cell kits (tm2.py): Delta (0,3,0) ii: INFEASIBLE (box +-2);
  (1,1,2) i and (1,2,1) i: INFEASIBLE; (1,-1,2) iv: connected, checker-clean chain with 40 cells (bound 20);
  (1,1,2) iv: 54 cells (bound 21).  **First connected zero-error mmwmmw screw chains, but >= 20 cells per body
  (load >= 24): the neighbour ring cannot beat PL22 with these kits.**  Each pad alone joins the core cheaply
  (tm_diag.py: 3-11 cells); together they collide with the neighbours' images.
- Feed-forward chain (ff.py: X_n carried by X_{n-1} (E) and X_{n-2} (C) - an open extension, inputs X0, X1): 550
  clean kits; (0,-1,-2) iv and (0,-2,-1) iv connect with 25 cells (bound 17), (-1,-2,0) ii 28 (bound 15),
  (-1,-2,-1) iv infeasible.  Better than the ring but still ~25 cells + 4-6 riders.
- Lesson: the push-then-pull kit spreads one body's pads over 7-8 x-layers on both lateral sides; any screw
  arrangement makes neighbouring images fight for the same space.  Fewer pads per body (not better routing) is
  what is needed.

## Plates clamped by towers (plates/, 22:40-23:30) - the user's original front-pull idea, now verified
- Rigid push-then-pull clamp = a tower (mmmmww rotation, window s, s+1) holding a pusher behind the plate's contact
  and a sticky 4 ahead in the same lane; both fire at s (push at s, pull at s+1); the plate rests at s+2 so nothing races.
  An mmwmmw plate of class c needs clamps at windows c+1 and c+4 (one tower of each window parity).
- Power: plate vs host relative offsets over the cycle are 0,1,2,1,1,1 (from the fire slot), so a redstone block on
  the plate beside the host's piston powers it at the fire slot only.  Two RBs on the plate's core column (at the
  pusher x and the sticky x) power pusher + sticky, and the same two RBs serve BOTH clamps if the two lanes sit on
  opposite sides of the core column.
- **Unit A** (`plates/unitA.py`): plate = core column RB,G,G,G,RB + contacts on +y and -y = 7 cells (5 glue, 2 RB),
  towers TA (window 1,2) and TB (window 4,5) each a 5-glue rod holding its pusher + sticky.  Checker clean;
  exported with `tools/spacetime_contract.py` (towers prescribed): **PASS 80/80 both orders, plate natural load
  7-8.**  2-fold symmetric (rot180 about the core + 3-slot shift swaps TA and TB).

## Log
- 21:26 notes written; next: exact single-template model (screw images) with 5 s cap.
- 22:10 tmodel results recorded (ring >= 20 cells, feed-forward 25 found / bound 15-17).
- 23:30 Unit A plate extension passes 80/80 (plate load 8); tools/spacetime_contract.py exporter.
