# mmwmmw extensions by hand (2026-12-08 evening, Opus; rule: every search <= 5 s)

Goal: low-PL mmwmmw back loop / chainable mmwmmw extension (3.333 bps).  Previous session (../mmwmmw_pl_20261208):
rider law (push-then-pull lifecycle = 4 riders per push, load = cells + 4), generic routers fail on connectivity.

## Status (2026-12-09 morning) - read this first
- **User verdict (2026-12-09 ~09:06): the PL18 twin does NOT meet the goal** - it is two complete mmmmww engines
  towing a passive plate; the back loop is still mmmmww.  The strict record stays bank/pl22 (PL22).
- (Not the goal) bank/pl18/twin_screw_mmwmmw_tailplate.flyer, 3.333 bps, 80/80 at PL18** (fails PL17).  Its rearmost
  body is a 16-cell mmwmmw plate pulled/pushed only by the rear hosts of two PL15 screws (twin engines, section
  "Twin engines").  Open question for the user: each screw still has its own mmmmww back ring just in front of the
  plate.
- PL17 is out of reach on PL15 engines: every rear host already runs at 15 (12 cells + 3 riders), a clamp costs
  2 pistons + a stub cell, and every stub-free / split / mid-host / front-pusher clamp needs a >= 23-cell plate.
- Extensions published (extension_bank/n4): n4_15 Unit A, n4_16 / n4_17 Unit AQ (P drives Q), n4_18 W3 (three
  plates on even windows), n4_19 Unit S (square clamps), n4_20 Unit L (two same-class plates pulling each other).
- Lemma (section "Which mmwmmw plates can drive each other"): a plate resting at r pushes only class r-1 and pulls
  class r-1 or its own class; so mutual drives are same-class pairs (Unit L) or the three-class cycle (W3), and both
  need hoppers, which is why every genuine mmwmmw loop costs >= 21-22 while a tower-pulled plate has no riders.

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

## Slot-level closure analysis (plates/closure.py, carry.py, rigid_sets.py)
Which sets of body words can close into a 3.333 flyer that contains P = mmwmmw class 0?  Per (body, move slot t)
one needs a push fired at t or a pull (sticky) fired at t-1; a piston fired at f is rigid on a host that rests
exactly at f, f+1, or a hopper that every moving slot has a carrier for; power = an RB with a unique relative
offset at f, or an observer on a body that moved at f-1 (unique among its pulses).  Rules that matter:
- **Push race**: a push at t on a victim that also moved at t-1 races the pusher's carrier (they were already
  adjacent at t-1).  So a move right after a move must be a pull.  Without this rule the analysis is wrong
  (it would admit 2-body {M0,M1} and Unit B).  With it, {M0,M1,M2} (= the PL22 record's word set) is feasible -
  a sanity check.
- **Carrier rule**: glue may sit beside a hopper in every slot except the hopper's fire slot while the glue moves
  (checker: touches_unfired_piston); at f+1 the piston is extended, i.e. immovable.  (An older, stricter rule -
  no glue in either frozen slot - wrongly killed everything below 5 bodies.)
- **Third-party RB drag**: an RB on X can't power a push on V if V moved at f-1 while X rested (V's contact slides
  past X's RB); pulls are fine.
Results (race rule on; symmetric = closed under the +3-slot shift):
- 2 bodies: none.  3 bodies: {M0,M1,M2} and {M0, mwmmmw, mmwmwm}.  **{P, TA, TB} (Unit A + its two towers) can't
  close**: T1 needs a move at slot 0 (only a fire-5 hopper; nobody carries it in slot 4) - proven, not just untried.
- 4 bodies, symmetric with towers: {M0, M2, T1, T4} (Unit A + a second plate Q of class 2) and {M0, M1, T2, T5}.
- **All-rigid** (no hoppers) needs all six tower windows + the plate (7 bodies).
- **Unit B (plate driven by the three even towers of screw6 / mixed_screw / hill_climb) is impossible**: P class 0
  must move at 2 right after moving at 1, i.e. a pull fired at 1, and no even tower rests at 1,2; any push at 2
  races.  Same for every class (relabel).  Even-window engines can't drive an mmwmmw plate with rigid / hopper
  pistons - they need an odd tower.
- {M0, M2, T1, T4} details: f0 hoppers (move 2,3,4,5) can only be carried by P in slot 5 (T1 moves in slot 0 at the
  same offset -> touches the unfired piston); fire-2 hoppers only by Q in slot 1.  So P must carry every fire-0 / 3
  hopper (T4's and Q's clamp pairs) at 5 / 2 and Q carries the P-observer stickies.  closed4.py / c5.py / aq.py hold
  checker-clean fixed parts (power exactly as planned) but routing the glue did not finish within 5 s: Q (symmetric
  under the rot180) must cross the axis that P occupies, and the hopper spots next to P's 7-cell core run out
  (each lane next to the core holds one fire-0 and no fire-3 hopper; spots next to P's RBs are forbidden because the
  RB would power the hopper at the wrong time).  Estimated loads: P 13-15 (+4 riders at slot 5), Q 16-18.

## Unit AQ' - two mmwmmw plates from two towers (plates/aq2.py, aq2_route.py, run_aq2.py) - PASS 80/80
Asymmetric (Q sits on top of P).  P = M0 clamped rigidly by prescribed towers T1 / T4 (Unit A); Q = M2 (rests 2,5)
moved only by hopper stickies:
- QB2 fire 0 (pull at 1) and QA2 fire 3 (pull at 4), Q's own RBs, sitting on P's two contacts (1,+-1,1) - P is
  their sole carrier in slots 5 / 2;
- Q5 fire 5 (pull at 0) and Q2 fire 2 (pull at 3), powered by P's observers (P pulses 2,3,5,0, offset unique),
  carried by Q itself (3,4 / 0,1) and by P (1,2 / 4,5).
P needs 2 observers + 2 glue cells above its core; the router (tight boxes, 3.3 s, OPTIMAL for the box) adds 8 P and
12 Q cells.  Checker clean; spacetime_contract export: **PASS 80/80 both orders**.  Loads: P 19 cells (22-23 with
3-4 riders), Q 18 (20-22), towers 7-9.  So the mechanism is sim-proven, but the loads are no better than PL22:
Q's four contacts spread over 5 x-layers (sticky contacts sit 2 behind, pusher contacts 1 ahead) and P has to grow
arms to carry Q5 / Q2.  Lessons: P is the unique slot-5 carrier of every fire-0 hopper, so a plate that hosts the
second plate's clamps should be built with spare lateral glue from the start; capping P <= 14 / Q <= 15 is
infeasible in the same boxes.

## Double Unit A (6 bodies, 2-fold symmetric) - built to the routing stage, abandoned on load (plates/d6*.py)
Bodies P = M0 (z 0) clamped by T1 / T4 and Q = M2 (z 3) clamped by T0 / T3 (Unit A twice, Q mirrored), symmetry
S = (slot + 3, x + 2, y -> -y) mapping P -> P, Q -> Q, T1 <-> T4, T0 <-> T3 (d6s.py builds every cell and piston
with its image).  Every tower move is a rigid pull/push by another tower (fire = host's first rest slot) except one
per tower: T4@3 / T0@3 are f2 hopper pulls, T1@0 / T3@0 their f5 images; Q is the only slot-1 carrier of an f2 hopper
(the only body moving at 1 and resting at 2).  The diagonal T1 -> T0 @2 (and T4 -> T3 @5) can instead be an f2 push
hopper carried by Q, which turns the tower graph from K4 into a ring T1-T3-T0-T4.
Rules found on the way (all checker-verified):
- Crossing the mirror plane: a tower cell at (a, 0, z) at slot 0 has its image at (a-1, 0, z), so a tower and its
  image tower always touch where they cross y = 0 -> they must be different materials (T1 honey / T4 slime,
  T0 / T3 likewise); each tower then has one same-material neighbour, and "bar" rods (cells only at the two clamp
  hosts on the plate's row) keep a same-material tower off its plate.
- Power without the plates: T4's observer powers T1's fire-1 pistons (T4 pulses 1-4, offset unique at 1), T0's
  observer powers T3's fire-3 pistons; T0's RB powers fire-2 hoppers (offset unique), P's observer too.
- Pipeline (each run < 5 s): per-module candidate scans with host / carrier feasibility tested on the cell AND its
  symmetric image together (materials break the symmetry), pairwise compatibility, DFS with conflict-directed
  backjumping on minimal infeasible carrier cores (d6joint2.py: CP-SAT over cells next to pistons only),
  then body-by-body routing (d6seq.py) with tools/spacetime_route.py (new: precomputed candidates).
- Result: complete jointly carrier-feasible module sets exist (d6pick3/4/5.py), but the loads are wrong.  With
  plate power (d6pick3) the plates collect RBs / observers / carriers (P needed 40 more cells to connect, 57 total);
  with tower power (d6pick4) the plates stay at 7 cells but each tower holds rod 7 + 5 hosted pistons + powering
  observers + hopper RBs + carriers = 15-20 cells before connection, i.e. pushes of 20-25.
- Why it cannot win: every body moves 4 slots of 6 and every piston rides some body in 4 slots, so riders per push
  average >= (#pistons / #bodies) >= 4.  Unit A puts all of a plate's 4 pistons on the towers (plate riders 0,
  tower riders 5+), the opposite of a balanced load.  A sub-22 engine has to spread pistons evenly, e.g. plates
  carrying hoppers for the towers.

## Unit AQ, symmetric and balanced - n4_17, PASS 80/80, every load <= 15 (plates/aq3.py, d6pickaqa1*, run_aq3.py)
The double-Unit-A pipeline in D6MODE=aq (bodies P, Q, T1, T4 only).  Q = M2 is moved by two symmetric hopper pairs:
A0s fire 0 / pull at 1 (Q's own RB; T4's RB would also do - offsets unique) and A5s fire 5 / pull at 0 (P's observer
is the only source for a fire-5 hopper: RBs never have a unique offset there).  Pairs of module candidates are
screened by the joint carrier CP-SAT with distance weights (D6BW biases carriers away from the plates), then routed
body by body with the symmetry tied.  Results (all checker-clean, max load):
- materials P S / Q H / T1 H / T4 S, bar rods: 20 (plates carry everything, d6pickaq1, 80/80), 18 with plate-biased
  carriers (aq3 / aq4; aq3 80/80);
- P S / Q H / T1 H / T4 H, line rods (honey towers never cross y = 0 here): **15** - P 13 cells + 2 riders, Q 11 + 3,
  towers 10 + 2-4 (d6pickaqa1, 80/80 both orders, sim max action 14 / 15) -> published as n4_17.
- caps below that (P <= 12, towers <= 9-12) leave a body disconnected (the router's flow model then fails; always
  check comps in d6seq.py show).
Lesson: the hopper carriers must be spread over plates and towers; then 4 bodies x (cells + ~3 riders) land at 15.

## Closed Unit AQ {P, Q, T1, T4} - dropped on the load estimate (plates/d6jl.py, d6ls.py, caq*.py)
Close n4_17 by letting the four bodies drive the towers too.  The race rule fixes the menu: T1 moves 3,4,5,0, so
T1@4, @5, @0 must be pulls - f3 hopper (last carrier P), f4 rigid on T4, f5 hopper (last carrier Q, power only a P
observer); T1@3 is an f3 push (P) or f2 pull (Q); Q@1 is the f0 pull A0s (P), Q@0 A5s (Q) or an f0 push (P).  16
pistons on 4 bodies, 6 rigid (towers) and 10 hoppers.
- New load estimate d6jl.py: CP-SAT over carrier cells next to pistons, minimising max over (body, move slot) of
  cells + carriers + riders + a Manhattan-MST connection estimate.  On n4_17 it says 17 (true 15), so it is a
  usable proxy.  Local search over module tuples (d6ls.py, 80 candidates per module, honey towers, line rods):
  best estimate 31 with connection, 19-20 without.  Routing the riders-only optimum (caqH2) gives 64 (Q 62 cells).
- Why: a pull hopper stays on its victim after the pull, and the towers are pulled three times in a row, so each
  tower carries its three pullers plus its three rigid pistons (6-9 riders at the slots where both towers move:
  pistons touching two co-moving bodies count for both); P is the only last carrier of the four f0 / f3 hoppers and
  holds the f2 / f5 observers.  No pick came near 22, so the closed AQ is dropped.

## Three plates behind a standard 3.333 screw (w3/) - first unit passes its contract in both orders
Every 3.333 mmmmww engine we have (screw6, openplus6, mixed_screw PL15/16/17) uses only the windows 0-1, 2-3, 4-5,
so Unit A's opposite-parity towers cannot be attached to any of them.  With only even windows, one plate cannot be
driven (its fourth move needs a carrier that moves at f-1 and rests at f, which no even tower is), but all three
mmwmmw classes together can: P (rests 1,4) clamp W23 f2 + rigid pull W45 f4 + f5 hopper carried last by Q;
Q (rests 2,5) clamp W01 f0 + rigid pull W23 f2 + f3 hopper carried last by R; R (rests 0,3) clamp W45 f4 + rigid pull
W01 f0 + f1 hopper carried last by P.  The hopper carriers form the forced cycle P -> Q -> R -> P.
- w3.py (base: plates + Unit A clamps + rods, layout W3LAY), w3j.py (module scan, load-estimate local search),
  w3seq.py / w3try.sh (body-by-body routing), run_w3.py (contract export).
- wp1 (layout P (0,0) lane +y, Q (y 2, z 3) lane +z, R (y -2, z 2) lane -z): checker clean, every body connected,
  max load 26 (plates 24-26, towers 16-21); contract PASS before_natural and after_natural (whole max action 24 / 26).
- ws12_1 (same layout, P's hopper restricted by W3ONLY to two positions, rip-up passes in w3opt.py): loads P 20,
  Q 22, R 22, W01 18, W23 7, W45 20; contract PASS 80/80 in both orders, whole max action 22.  Published as n4_18.
- ws11_15 had model load 22 but failed in sim: Q's pull dragged R's observer while R also moved.  Fixed in
  tools/spacetime.py (drags_moving_source: moving glue must not touch a foreign RB/observer even if that body moves
  in the same slot, because pushes run one at a time).

- Square clamps in W3 (w3.py W3CLAMP=square: one host cell, pistons at r+a / r+b, plate RB r; drive.sh with CX0/CX1
  for the module x range; 04:25-04:35): the load estimate does not move (20-23 on four layouts, vs 18-20 with Unit A)
  and the first routes are 33-53.  The plates' cost is their hopper / carrier modules, not the clamp.

## Closed c3 (three plates + three even towers, all moves inside) - dropped on the estimate (c3/)
The towers follow the plates' pattern one level up (race rule): W01 clamp by W23 f2 + f3 hopper (last carrier R) +
rigid pull f4 on W45; W23 clamp by W45 f4 + f5 hopper (Q) + rigid pull f0 on W01; W45 clamp by W01 f0 + f1 hopper
(P) + rigid pull f2 on W23.  Every fire slot then has a last carrier (f1 / f3 / f5 only plates).  Interaction graph
= octahedron (plate triangle, tower triangle, hexagon of clamps / pulls).
- Layout (c3/lay3.py): with each tower's rod next to its own core the cycle of three clamps has odd parity on the
  grid (3 x (1 + 2) steps), so one tower needs a 2-step core-rod link; tower pairs clamp each other, so line rods
  would need three pairwise different materials - bar posts (cells only at the two piston hosts) remove that.
- Each tower hosts 6 rigid pistons (2 clamps + 2 rigid pulls), so tower loads >= cells + 6.  Load estimate after
  local search: 35 (best layout); two of three layouts had no carrier-feasible module tuple at all (W45's modules).
  Not pursued further; balancing would need tower clamps made of hoppers carried by the plates.

## Twin engines: odd-window towers from a time-shifted copy (twin/) - works, but no cheap mmwmmw back
Unit A (n4_15, plate load 8) needs one tower of each window parity; every 3.333 engine has only even windows.  A
second copy of the PL15 mixed screw, rotated 180 deg about an x-parallel line and started 3 slots later (its state at
tick 6), has the odd windows {1,2},{3,4},{5,0}.  The two engines never touch for many (2Ya, 2Za) placements
(place.py / occw.feasible) and the pair flies at 3.333 bps, PL15, 0 failures (twin0.py, build.py clamps=False).
The engine is random (hopper roles change from cycle to cycle, the state is not 12-periodic), so it cannot be
imported into tools/spacetime.py; occw.py instead records, per slot, every cell any engine block ever visits in a
600-tick run, and cand*.py place clamps only where no engine block ever comes (<1 s each).
- Hosting costs: every rear body of every 3.333 engine we have (mixed_screw PL15/16/17, screw6, openplus6) already
  runs at the engine's PL (PL15: B10/B11 = 12 cells + 3 riders = 15 in all four moves).  A clamp adds 2 riders plus
  any stub cells.
- cand.py (clamp square around one host cell, no stub): 0 of 80 clean - the plate (beside the host) runs into the
  engine.  cand2/cand3 (Unit A geometry, honey stubs on B11): clean only with 4-cell stubs (host ~21), and then the
  plate sits beside / above the engine's rear, not behind it.
- Plate fully behind a rear host: the pusher must sit behind the contact and the plate moves 2 relative to the host,
  so the stub is >= 5-6 cells (host 22-23).  cand3.py 7 behind 10: 0 clean.  **Dead end for an mmwmmw back.**
- All-pull plate behind rear faces (stickies glued straight onto rear faces, no stubs, host 16) needs host windows
  {0,1},{1,2},{3,4},{4,5}: four engine copies (shifts 0,3,1,4), whose rear hosts are >= ~12 apart -> a ~20-cell plate.
- **Front demo: twin_unitA_front_pl19.flyer - 3.333 bps, 80/80 RNG/phase cases at PL19 (fails PL18).**  gen.py B86 5
  (general host / window version of cand3) + build2.py: Unit A plate (7 cells, word mmwmmw, plate load 7-8) clamped by
  the front host B86 (W01, load 13) of E and its image in O (window 3,4), each with a 4-cell slime rod forward; the
  host + rod + 2 pistons is the max (19).  First flyer with one of our mmwmmw extensions driven by real engines; it
  proves the time-shifted twin supplies the odd window in sim.  The plate is at the FRONT, so it does not meet the goal.
- **Back version: flyers/bank/pl18/twin_screw_mmwmmw_tailplate.flyer - 3.333 bps, 80/80 at PL18 (fails PL17); the
  mmwmmw plate is the only rearmost body at every sampled tick.**  Square clamp instead of Unit A's lane clamp:
  host glue h (one honey stub cell on B11's top, (17,10,11) at tick 0), pusher h-p and sticky h-s at the same x,
  plate RB r = h-p-s touching both (sq2.py finds the E-side clamps, 33 with a 1-cell stub, none without).  The twin
  axis passes through r, so O's clamp (the rot180 image, fires 3 slots later) shares that RB.  Plate = r + pushed
  contact r+p+x + pulled contact r+s-3x + images, glue routed by BFS through cells no engine block ever visits or
  touches (sq3.py), then a 2-cell tail back past the engines' rear (tail.py).  Plate 16 cells (word wmmwmm), host
  B11 12 cells + stub + 2 pistons + 3 riders = 18 (the max); engines 15.  build2.py writes the flyer.
  Caveat for the goal: the back is one trailing plate pulled by the engines' rear towers (the "front towers pull
  the back" picture), not an mmwmmw loop; the screws' mmmmww rear bodies sit right in front of it.
- PL17 attempts (all fail): stub-free clamps on B11 (free.py: 64 clamps, separate plate RBs) route only with
  >= 23-cell plates (fr3.py); pusher on B11 + sticky on B44 (same window, load 13; free.py B11+B44, 138 clamps):
  >= 23 cells; square clamp on B44 (gen.py entry): 5 clamps, no plate under 23; removing any B11 cell breaks the engine
  (trim.py).  So PL18 = 15 (rear host) + 1 stub + 2 pistons is the floor for clamps on these engines.
- More PL17 attempts (04:35-04:45, all fail): stub-free clamps on B10 (free.py B10 + fr3.py: 64 clamps, min plate 23)
  and on the union B11+B10 (272 clamps, pusher and sticky may sit on different rear bodies: min 23 again); mid hosts
  B43 / B44 (load 12-13, so a 3-cell stub still fits PL17; sq2.py KS=3 -> 28 clamps each) give 15-cell plates, but
  those sit at plate x 24-28, level with the mid bodies, and the tail back past the rear bodies (x <= 19) costs >= 6
  more cells.  All fifteen-load bodies of the engine (B10/B11, B14/B15, B28/B29, B64-B67) would need the same +3.
  Two more variants (04:45-04:55): pushers riding in front of a host cell (pushed from behind, no glue needed;
  free.py FRONT=1: 136 clamps on B11) -> min plate 23; split square clamps over B11 + B44 with stub budgets 1 / 3
  (sq4.py: 22 clamps with both hosts <= 17, even stub-free on B44 at load 15) -> the RB sits inside the engine
  (y = 7) and the plates need >= 24 cells.  Load bookkeeping that decides it: the rear hosts are 12 cells + 3 riders,
  and one rider (the hopper that pushes B15 at slot 4) rides B11 in all four of its moves, so B11 cannot drop to 14
  without re-routing the engine's own hoppers.
- Why the plate stays passive: in this model every piston is frozen in its fire slot and the next one and moves in
  the other four, i.e. it has a tower word.  Only towers can hold rigid pistons; anything a plate does to another
  body goes through hoppers, and hoppers are riders (the all-hopper ring of part 1 costs >= 21 cells per body, W3
  20-22).  A plate pulled only by towers has no riders at all, which is why it is the cheapest mmwmmw back.
- Checked on paper (05:15), all >= 18 again: (a) clamp pistons as hoppers instead of glued - any piston with the
  host's window moves in lockstep with it, so if it ever touches the host it is the host's rider in all four moves;
  the last carrier before an f4 piston fires must rest at 4 and move at 3, i.e. a window-4,5 body (B11 or a mid body,
  whose stub tentacle back to the plate costs >= 4 cells); (b) Unit L on the twin (plates pull each other, hosts pull
  once): each rear host then takes 2 stickies + the f0-hopper power + carry riders (>= 19) and the plates are 19+3;
  (c) a 3-plate loop with one hopper per plate: classes 1 and 2 need window-2,3 / 0,1 hosts, which sit mid-engine on
  the seam (B65, B31 / B87), so those plates would need tails.
- Engine rear in numbers (mmw-loadbreak on round4/mixed_screw_pl15.flyer, ticks 144-168): the two rear bodies (A slime,
  B honey, word mwwmmm) move with 10 glue + 2 RBs + 3 pistons = 15 in every move; one piston (A's rigid pusher on C, at
  A's rear layer) rides in all four moves, the other two are C's hoppers and change from move to move and from cycle
  to cycle (the engine is random).  Twenty bodies, a dozen at 15: there is no slack to move a rider onto a neighbour.
- All-pull plate on two twins (05:25, paper): pulls only (the plate is behind the rear, so nobody can push it), one
  sticky per host on the host's rear face, host 15 + 1 = 16, plate riders 0.  Class r needs host windows {r,r+1},
  {r+1,r+2}, {r+3,r+4}, {r+4,r+5} = twin (E, O) plus a second twin shifted one slot.  Fails on power: the stickies of
  windows {r,r+1} and {r+3,r+4} fire while the plate rests (a plate RB stays beside the sticky at f+1, so it never
  retracts), and a plate observer pulses after every plate move with contact offsets -1,-1,-2,-2 at r+2, r+3, r+5, r
  (contact 2 behind the face at the fire slot), so the fire-slot offset is not unique; the host and its engine have no
  block moving at the fire slot beside its rear face.  It would need a second plate of class r+1 (moves at r and r+3)
  carrying the RBs, i.e. a third twin.  The {r+1,r+2} / {r+4,r+5} stickies are fine: a plate RB three ahead of the
  contact is beside the sticky only at the fire slot (offsets 0,+1,+2,+1,+1,+1).
  Two plates P (class r) and Q (class r+1) power each other's resting-slot stickies (P moves at r+1, r+4 when Q's
  fire; Q moves at r, r+3 when P's fire), every host stays at 16, but Q adds windows {r+2,r+3}, {r+5,r}: three twins
  (all six windows), whose rear hosts spread over ~30 cells of cross-section, so each plate needs >= 25 cells.  Dropped.
- Goal caveat (open question for the user): each screw keeps its own mmmmww back ring right in front of the plate,
  so the flyer may still count as "the normal mmmmww loop in the back".
- What remains: the engines' front bodies have slack (PL15 B83-B86: 9-13), so Unit A plates can ride the FRONT or
  middle of a twin flyer at PL ~16-17 - not the goal.  Beating PL22 with an mmwmmw back via towers needs an engine
  whose rear bodies have slack (rear bodies without hopper riders), or a self-driven mmwmmw ring with <= 16-cell bodies.

## Which mmwmmw plates can drive each other (slot-model lemma, 05:00) and Unit L = n4_20 (plates/unitL*.py)
Every piston has a tower word (frozen in its fire slot and the next), so a plate X (rests r, r+3) acts on others
only through hoppers it carries, and it can be the last carrier only of hoppers firing at r or r+3.  A hopper firing
at f moves its victim at f (push: victim must rest at f-1) or at f+1 (pull).  So X can push only plates of class
r-1, and pull plates of class r-1 or of its own class r.  Consequences:
- two plates of different classes can never drive each other (X -> class r-1 -> class r-2, never back to r): a
  mutual drive between distinct classes needs all three classes (the W3 cycle P -> Q -> R -> P);
- two plates of the SAME class can, with hopper pulls only: X's hoppers fire at r / r+3 and pull Y at r+1 / r+4, and
  vice versa.  The second move of each pair (r+2, r+5) must then be a tower pull (sticky on a tower with window
  (r+1, r+2) / (r+4, r+5): one even, one odd), and every hopper needs a carrier at r+3 / r (both plates rest), which
  only a tower can be.  Power: a f0 hopper sees a unique offset only against the window-(4,5) tower.
Unit L (unitL.py) builds this for class 0 with towers T4 / T1, 2-fold symmetric by construction (state(t+3) =
R(state(t)) + 2x, so Y = R(X) at slot 4).  First draft: 4 checker errors, all one kind - the tower cell that carries
both f0 hoppers at slot 3 lands next to the plates' contact column at slot 0 (towers trail the plates by 2 there),
and a tower can avoid only one plate material.  Loads in the draft: plates 15 cells + 2-4 riders = 17-19, towers
3 + 2-4.  As a flyer back the towers are engine rear hosts, and each would take 2 stickies + an RB + carry cells (>= 19),
worse than the passive plate's 18 - but as an extension it is new (first mutual mmwmmw pair), so it was finished:
- unitL2.py: anchors only (T4 glue + RB, X's contacts / pulled cells / RBs, 4 stickies + 4 hoppers given once, images
  added), glue by spacetime_route with the symmetry tied (slot-0 tie: X -> Y R(p), T4 -> T1 R(p)+1x, T1 -> T4 R(p)-1x).
  The draft's errors came from materials: a tower that carries a hopper at r+3 touches the victim's pulled cell at
  r, so towers honey, plates both slime (and X, Y never touch).  Flow connectivity (lazy cuts did not converge).
- Routes (4-5 s each): 20-24 cells per plate over 9 RB placements; best RBs (0,2,2) / (0,1,-3): plates 19 cells,
  load 22 (greedy trim removes nothing).  A compact variant (towers at z = +-1) found only 39-cell plates in the
  budget and is infeasible in tight boxes; cell caps <= 18 and the minload objective time out.
- run_unitL.py unitL_sol22.json: PASS 80/80 both orders (sim max action 20 / 22, tower inputs <= 7).
  Published as extension n4_20.

## Log
- 21:26 notes written; next: exact single-template model (screw images) with 5 s cap.
- 22:10 tmodel results recorded (ring >= 20 cells, feed-forward 25 found / bound 15-17).
- 23:30 Unit A plate extension passes 80/80 (plate load 8); tools/spacetime_contract.py exporter.
- ~23:50 double Unit A routed to carrier level; dropped on the load argument (notes above).
- ~00:05 symmetric Unit AQ at load 15 (n4_17) published.
- ~00:45 closed AQ dropped (estimate 31); three-plate unit behind an even-window screw passes (load 26).
- ~01:25 closed c3 estimated 35 and dropped; w3 seed sweep reaches load 22.
- ~02:00 ws12_1 published as n4_18 (publish.py now reads per-port caps and the stroke count from drive.txt).
- ~04:05 twin engines: pair flies at PL15; Unit A on rear hosts costs >= 4-6 stub cells (host 21-23); dropped for the back.
- ~04:10 twin front demo: Unit A plate on host B86 + image, 80/80 at PL19 (twin_unitA_front_pl19.flyer).
- ~04:16 square clamp + 1-cell stub + tail: plate is the rear, 80/80 at PL18 (banked pl18/twin_screw_mmwmmw_tailplate).
- ~04:20 PL17 attempts failed (stub-free clamps need >= 23-cell plates; no B11 cell removable; host B44 has no route); Unit S (square clamps, towers 1 cell + 2 pistons, plate 14) PASS 80/80 both orders, published n4_19.
- ~04:45 W3 with square clamps: no gain (estimate 20-23).  PL17 on the twin: B10, B11+B10 stub-free clamps and mid hosts B43/B44 with stubs all fail (plates >= 23, or 15 + a >= 6-cell tail).
- ~04:55 front-pusher clamps and B11+B44 split clamps (sq4.py) also fail; PL18 recorded as the floor for clamps on PL15 rear hosts.
- ~05:00 lemma: plates drive only class r-1 (push/pull) or their own class (pull); Unit L (two same-class plates pulling each other) drafted, 4 errors, dropped on cost.
- ~05:15 Unit L routed (unitL2.py, tied symmetry): plates 19 cells / load 22, PASS 80/80 both orders, published n4_20.
- ~05:20 Unit L with the f0 hoppers moved out in z (hoppers z 3/5, T4 RB z 4, X pulled cells (-3,0,3)/(-3,0,-5)):
  z+1 collides (X and Y glue touch), z+2 has a clean base but routes to plates of 36 cells, greedy trim 33 + riders
  (load 37); warm-started bounded runs time out at 5 s.  n4_20 (19-cell plates, load 22) stays the best Unit L.
- ~05:30 PL22 record re-read (flyer_graph + mmw-loadbreak): bodies A / B slime 15 glue, C honey 14, each + 1 RB + 1
  observer; pushes carry 5 pistons (22 for A / B, 21 for C), pulls 3.  So PL21 needs one glue cell less on A and B.
  pl22trim/trim1.py: every single glue-cell removal from A or B stops the flyer (distance <= 1 at PL21), i.e. there is
  no free cell to drop.
- ~05:31 split clamp with stubs, pusher on B11 and sticky on B10 (each host 15 + 1 stub + 1 piston = 17): sq4.py
  B11 1 15 B10 1 15 17 finds 0 square clamps (the hosts are 5 rows apart, y 8-9 vs 2-3).  A split with separate
  plate RBs would need the twin image to pair B11 with O's B10: Y2 = 11 is feasible only side by side in z (Z2 10-13 or
  42-47, the engine spans z 6-22), which puts the hosts (z 11-17) >= 11 apart; with O above E (the PL18 placement)
  only B11 and its image are close.  So no PL17 here either.
- ~05:32 why the PL18 shape is forced on the twin: a body moved only by the two twin rear hosts (fire slots 4 and 1)
  moves at 4, 5 (push, pull of the E host) and 1, 2 (O host), i.e. it is an mmwmmw plate of class 0, and each host
  must give a push and a pull from one fire slot: 2 pistons per host.  Glued straight onto the host they need a >= 23-cell
  plate (engine geometry), so one stub cell: 15 + 1 + 2 = 18.  Two more same-window hosts would split the pistons (16-17
  each) but a same-phase rot180 copy pairs only with its own axis, and the E-pair and O-pair clusters are then
  2 x (axis distance) >= the engine width (~12) apart: plate >= ~20.
- ~05:34 related prior art: hill_climb_3p333/round7/novel_demos/mmwmmw_glazed_conductor_demo.flyer (another agent's
  spacious demo, peak action 1268) is a 3.333 flyer whose rearmost body is an mmwmmw plate.  flyer_graph: six towers
  A-F (all six windows) and three plates G, H, I (all three classes) as nested shells, plates outside (G is the
  rear, x 14).  Each plate is clamped (rigid push + pull) by two towers of opposite parity; each tower gets a rigid
  push and a pull from towers and two hoppers carried by a plate.  2-fold compatible (rot180 + 3 slots maps A<->D,
  B<->E, C<->F and each plate to itself).  36 pistons over 36 moves -> rider law ~ cells + 4 per move, and the
  six-tower part is the double-Unit-A / c3 routing problem that ended at 20-35 here; a compact build would need
  <= 17-cell bodies to beat PL22.  Not attempted (5 s cap); recorded as the one closed mmwmmw-back architecture with
  zero-rider plate drives.  Estimate from the closed c3 (towers with 6 rigid pistons -> 35): towers here host 4-5
  riders (2 clamp pistons, a rigid push, shared stickies), so ~cells + 5 for the towers, likely 22-25 when routed.
- ~05:37 B11's two RBs ((16,9,11), (16,9,13) at tick 0) as the cell to save: removing either (with its O image) stops
  the PL18 flyer even at PL18 (twin/rbtrim.py: distance 4, 800+ failures); they power engine hoppers at (x,8,11) /
  (x,9,12) inside the engine (y <= 9), where the plate (y >= 10) cannot put a replacement RB.
- ~05:38 Unit L with plates of different materials (X slime, Y honey, so they could touch and pack closer): no carrier
  for the f0 hoppers at slot 3.  Only T4 can carry them there (T1 moves 3,4,5,0, so a T1 cell beside the hopper at 3
  is beside it again at its fire slot 0 while T1 moves: touches_unfired), and T4 then touches both victims' pulled
  cells -> both plates must differ from T4 -> same material.  The material rule is forced.
- ~05:41 tools/slot_closure.py (new shared tool, README): closure options + rider floor by CP-SAT for any word set.
  Since every piston rides in 4 of 6 slots and each move needs its own piston, a closed word set averages exactly
  4 riders per move, so its max riders is >= 4 (load >= cells + 4 somewhere).  Floors: {M0,M1,M2} 4 (the PL22 set;
  the record's pushes carry 5), {M0,M1,M2,T0..T5} (round-7 set) 4, {M0,T1,T2,T4,T5} (one plate + four towers, the
  smallest symmetric closed set with a single plate: Unit A clamps + tower ring, plate carries the tower hoppers) 5,
  {M0,M1,M2,T0,T3} 5, {M0,M1,M2,T1,T4} 5.  So a closed sub-18 mmwmmw back needs bodies of <= 13 cells including power
  blocks; the twin avoids the floor on the plate only because the plate's pistons ride the engine.
- ~05:49 Unit L with tower observers instead of plate RBs (plates/unitL3.py, ul3probe.py, ul3diag.py): T1 pulses at
  4, 5, 0, 1 with offsets (T1 - T4) -2, -1, 0, 0, so a T1 observer powers T4's fire-4 stickies at 4 only (image: T4
  observer for T1's fire-1 stickies).  One observer facing T4's glue between both stickies fails (it sits beside
  that glue again in slot 3 while T4 moves: drags_moving_source); one observer per sticky facing it directly is
  checker-clean.  Observers beside the plates' carrier spots kill the hopper carriers; on the far side (y = +-2) the
  base is clean and the plates route to 14 cells (load 17, vs 19 / 22) when the towers need not connect, but every
  tower must reach both stickies of the other tower (T4 core at z = +2, T1's stickies at z = -2), so the two honey
  towers' arms cross each other: INFEASIBLE / no answer in 5 s in every box tried.  Power has to stay on the plates.
- ~05:52 Unit L4 = n4_21 (plates/unitL4.py, unitL4_spec18.json, unitL4_sol18.json, run_unitL4.py, ul4trim.py): the
  stickies' observers on two extra power towers P1 / P4 (same words as T1 / T4, slime, 2 observers + 9 glue each)
  instead of on T1 / T4 (whose arms crossed).  A hand-made 10-cell plate core (contacts + spine at x - 1, kept off
  Y's contacts) plus 5 routed carrier cells (OPTIMAL given the core): plates 15 cells, load 18 (n4_20: 22).
  Contract PASS 80/80 both orders (sim max action 16 / 18).  The router alone (no hand core) found only 18-22-cell
  plates in 5 s; with no anchor glue the router left the power towers as bare observers (it does not ask a body
  without glue to be connected), so each power tower gets two anchor cells.
- ~06:15 strict closed loop, push-then-pull 3-plate ring (ring3s/): r3.py builds A / B / C (classes 0 / 1 / 2), each
  plate mapped to itself by rot180 about the x-line (y, z) = (0.5, 0.5) + 3 slots (tie = R, no x shift since every
  class has D(3) = 2).  New lane shape: the run's pusher and sticky sit in **diagonal** lanes with the pulled cell 4
  behind the contact, so both fire at the same x: one RB on the shared lateral column powers all four of a body's
  pistons (pw.py), and one carrier pad on the other shared column carries a whole pusher + sticky pair.  Compact
  layout s4.json (A (2,0)/(3,1), B (0,2)/(1,3), C (2,2)/(3,3) at x0 + 2, images across the axis): checker-clean base,
  unconnected routing OPTIMAL at **12 cells per body, exactly 4 riders, load 16** (0.8 s).  Connected: INFEASIBLE
  for x in [-5, 1] (C's contacts sit at x 2), UNKNOWN in 5 s for every box that contains the answer (also with
  maxadd 33, i.e. bodies <= 17).  greedy.py (shortest checker-clean paths, cells with their images) joins A and C
  with 54-66 cells and cannot join B.  Reason: each half body must bridge its contact to its pulled cell 4 layers
  back (>= 5 cells outside the lanes) and the two halves must meet across the axis, all doubled by the symmetry.
- ~06:15 PL22 record re-timed to push-then-pull on its own glue (rec.py): only 4 hard errors (A's glue in front of a
  pusher, B beside its own unfired sticky) + 12 carrier gaps; but power needs 3 sources per body (recpw.py: one RB
  serves both stickies of A or C, the pushers need one each), so 15 glue + 3 = 18 cells before any repair: no PL21.
- ~09:08 cross core (ring3s/cross.py): spine (x0..x0+2) on a centre column, the four contacts at x0 on the four
  lanes around it (pushers +-y, stickies +-z, each sticky pulls the cell beside the pushed contact), RBs at x0-1
  (both pushers) and x0+3 (both stickies) on the centre column: 9 cells, checker-clean alone for all three classes,
  own rider 1.  crosskit.py lists the pads: E pushes the pushers from behind (lane cell x0-4), C sits beside the
  pushers at x0-2 and beyond the sticky lanes at x0+1 / x0+2.
- ~09:12 6-ring of cross plates (r6.py: X_n class n mod 3, rot180 + 3 slots maps X_n -> X_{n+3}, materials S/H
  alternate so the symmetry swaps them; R6PADS = pad-only candidates, 1.5 s): unconnected optimum 7-8 pads per
  body; with minload 17 cells and 5 riders (4 + the cross's own rider) = **22 before any join**.  Dead: the cross
  keeps pusher and sticky 4 layers apart, so every piston needs its own pad (8 per body).
- Trade-off found (both ring3s variants): one pad per pusher + sticky pair needs them at the same x in diagonal
  lanes, i.e. the pulled cell 4 behind the contact, which costs a >= 5-cell bridge per run; a compact core keeps
  them 4 apart and doubles the pads.  Either way ~ +4 cells.  The way out would be bridges / contacts that double as
  the neighbours' pads (braid), not a better router.
- ~09:14-09:24 split plate + rings (ring3s/split.py, pair.py, links.py, ring6.py, ring6b.py, octa.py, cover.py,
  ring6route.py).  Split plate: P pusher / sticky lanes diagonal around one column N (and Q the other two lanes),
  pulled cells 4 behind the contacts, one RB at (x0-1, N) fires all four pistons, hubs on N at x0 and x0-4, bridge
  in column 2u from x0 to x0-4 + the lane cell behind the pusher: **13 cells, clean alone, own rider 1 in two
  moves**.  Kit: E pads at the corner columns (1,1) / (-1,-1) at x0-3 (one cell carries a whole pusher + sticky
  pair), C pads at (1,-1) / (-1,1) at x0-2.  pair.py: a neighbour's core (its pulled cell / bridge) can be such a
  pad for free (C at (dx, dy, dz) = (-2..1, -3, +-1) covers 6 of V's 14 needs).
  links.py tabulates every clean placement of a ring successor (class v+1, any quarter turn) with the needs each
  side covers for free and the remaining pad options.  6-ring (2-fold, X_n -> X_{n+3}): 21k closing chains;
  the clean ones cover ~19 of 42 needs from cores, every need is coverable by one tied pad (cover.py), unconnected
  routing gives 15-16 cells and **max load 21** (chains 0 / 5 / 21 of ring6_clean_200.json), but the pads sit 2-7
  cells from their bodies: connected routing INFEASIBLE with margin 1, and the size estimate (ring6b.py, pad =
  Manhattan distance to the carrier) is >= 23 cells for every chain.  Octahedral variant (carriers also X_{n+-2},
  octa.py): table coverage 27 / 42 but every such packing collides; the clean ones are plain rings again.
  Verdict: no strict mmwmmw loop below PL22 from split or cross plates; the pads, not the cores, are the cost.
- ~09:30-09:50 **front power for the PL22 record** (ptower/; idea: the record is a self-driving mmwmmw loop, so let
  the front supply only power).  Record power map (pt3.py): each body's RB powers the two stickies that pull the next
  body (A's RB -> S11 f0 + S8 f3, B's -> S40 f2 + S60 f5, C's -> S26 f1 + S51 f4); each observer powers two pushers
  (deep inside, x 1-6: no one-cell source on any other body can replace them).  Loads: A / B 15 glue + RB + obs + 5
  riders = 22, C 21, so dropping the RBs of A and B would give PL21 if the front can power four stickies.
  - One-cell power towers (pt1/pt2/pt3, slot model): every sticky can be powered from a tower; with the twin engine
    started at record phase k = 2 (record slot = engine slot + 2) E's rear hosts (window {0,1}) take S8 (observer) +
    S40 (RB) and O's rear hosts (window {3,4}) take S11 (observer) + S60 (RB) - exactly A's and B's roles.  No phase
    serves all three bodies, and no record body can take another body's RB role (mv1.py: 0 clean cells).
  - Placement on the real twin (pe.py E side, pa.py O side, pgeo.py joint stubs, engine occupancy from snaps.csv):
    placements exist (record behind / beside the rear hosts, power cells on host stubs), but the cheapest joint
    routing adds 7 cells to a rear host (anchor cell + 4-5-cell stub + second power cell): host 15 + 7 = 22 = no gain.
  - Power plate D instead (one body, record-frame word mwmmwm, all four roles; dcap2.py): 15 cells for the cap alone
    (4 power + 11 glue around the record's moving front) + clamp parts -> > 21.  Dead.
  - Re-routing record bodies with the others fixed (rip.py, spacetime_route with caps): A, B <= 16 and C <= 15
    INFEASIBLE (margin 1-2, < 3 s each); A + B together <= 16 and all three <= 16 also INFEASIBLE.  The record's glue
    is minimal for its pistons, so PL21 needs a different piston layout, not trimming.
  - Relaxed stub rules (stubs may touch engine / record glue of the other material, pgeo.py RELAX / RELAXENG):
    still >= 7 cells per host side (the two spots of a side are ~4 apart and on the record's moving front).
- ~09:55 idea #4 of mmwpull/FINDINGS ("template without the back cell C'": X carries V's pushers instead) on the
  record's own placement (ptower/cp4.py): C' cells A (2,5,4), B (0,3,7), C (2,1,3); with C' forbidden the
  cheapest fix re-adds 3-5 cells on V itself (B +5, C +4, A +4), never a carry by X.  Needs a new placement search
  (mmwpull/gen.py at ~17 builds/s, loads ~30 before trim/ILP) - not done (blind search).
- ~10:00 6-ring of pull-twice bodies (ring6p/build6.py: template + observer + RBs on X, R = rot180 images): the
  record's own 3-ring rebuilt at template level is checker-clean (only carrier gaps), but routing it from the
  template needs boxes of margin >= 3 (a carrier cell 4 layers behind the template) and spacetime_route does not
  finish in 5 s (flow or lazy).  The record's routing came from the greedy builder + ILP, not available under 5 s.
- ~10:15 symmetric rings from the record's own links (ring6p/rec6.py, axes.py, fix6.py, rip6.py, ringk.py, fly6.py):
  the record is the 3-ring C -> B -> A -> C (by wait).  Keep C -> B and B -> A with their record glue, drop the A <-> C
  link glue (link.py: A (5,2,4), C (3,4,5), (3,3,4)) and close the chain with images under R = rot180 (6 bodies) or
  rot90 (12 bodies) about an x-line.  axes.py ranks axes by how close the new carry needs sit to existing glue, then
  the checker screens collisions: fold 2 clean at (cy2, cz2) = (7,5), (8,5); fold 4 at (1,15), (-1,7), (-1,9), (2,16).
  - Keeping the record geometry and only adding pads fails: A's pusher P38 sits inside C0's honey, every R(C) pad
    touches C0 (honey-honey glue_contact).  Ripping the C copies (victim cells + sources + hard-powered glue kept)
    and routing them with the rotation as tie works: C copies 11 routed cells (16 total), A copies get 1 pad, RB on
    A at the record cell (6,2,4) powers the next C copy's stickies.  0 checker errors, model load 22.
  - Sim: 3.333 bps from all 6 start slots at PL22, fails at PL21; 80/80 bank audit -> banked
    flyers/bank/pl22/pull_twice_mmwmmw_ring6.flyer (axis 7,5) and pull_twice_mmwmmw_ring12.flyer (fold 4, axis -1,7).
  - PL21 needs every body <= 16 cells (5 riders, pull-twice floor): rip A or B alone at cap 16 INFEASIBLE (margin
    1, 2), all three ripped at cap 16 INFEASIBLE (margin 0) / UNKNOWN (margin 1, 5 s); C at cap 15 INFEASIBLE.
  - Observer -> RB swap (obsrb.py): in every lifecycle the carrier's RB slots equal the carried pushers' fire slots
    (A's RB: C's S11/S8 at f0/f3 and B's P49/P24 at f0/f3, ...), so one RB could in principle replace an observer.
    Measured: an added RB on the carrier fixes the pushers' power (A: X3 (4,3,0); B: X2 (1,4,6); C: X1 (3,2,4)) but
    touches the other copy's slime (drags) and costs a cell on the carrier; as a REPLACEMENT of the carrier's own
    RB nothing clears all four powers (best 4 errors left).  Swapping all three is cell-neutral.  No gain.

## Push-then-pull closed mmwmmw rings (ptp/, 10:20-10:52) - first sim-verified, PL22, banked
Rider law (mmwmmw_pl_20261208/NOTES): pull-twice floor = cells + 5, push-then-pull floor = cells + 4.  Each run of a
class-r body starts with a push (pusher at contact-1, fires r+1 / r+4) and ends with a sticky pull (sticky at
contact+3, fires with the pusher, pulls one slot later).
- ptp1.py re-times the record's lanes; pow1.py: every body powers its own four pistons with two RBs on a shared lateral
  of its diagonal lane pair (x0-1: both pushers, x0+3: both stickies) - Unit A's core column RB,G,G,G,RB.
  The record's lanes are too spread: connected bodies 19-20 cells, load 26 (rt2.py).
- gen2.py: parametric geometries (lane pair, contact x0, core column per body) + two-phase routing.  Pitfalls found:
  route() leaves its answer in the design (a second phase on the same design treats the pads as fixed - fake
  "connected" answers); the checker does not test connectivity (gen2.comps does); a core column next to a foreign lane
  powers that lane's pistons (pinwheel layouts die on power).
- Tight chains (chain6.py / chain12.py): successor's core column touches the predecessor's free shared column (and no
  foreign lane).  A chain steps by (2,1); 3-rings and rot180 6-rings cannot close; the rot90 12-ring closes with one
  connecting layer at each corner (256 layouts, chain4.json).  Materials alternate (period 2) while classes repeat
  (period 3), so rot90 is a geometric symmetry only (X0 S / X3 H); rot180 keeps both.
- tools/spacetime_route.py lazy cuts fixed: components made only of added cells were never cut (floating pads were
  returned as connected); a redstone block shared by two components made the cut infinite.  Now every component off
  the root gets a separator cut (an implication for added-only components).
- Routing that works: (1) flow connectivity in feasibility mode (first=True) with the rot90 tie gives a connected but
  fat ring (40-cell bodies); (2) coordinate descent rip12.py / rip12m.py: rip one body type (all its rot90 images)
  to its core and re-route it with everything else fixed (1-3 s per step).  pipe90.sh does both.
- Result (geometry 0, contact offsets 0): bodies 16 (corner) / 14 / 14, model load 22 = sim: 3.333 bps from all 6
  start slots at PL22, fails at PL21; 80/80 -> banked flyers/bank/pl22/push_pull_mmwmmw_ring12.flyer.  Loads: middle
  bodies 14 + 4..6 riders = 18-20; corners 16 + 6 = 22 at slots 2 / 5.  Riders alternate 4 / 6 (not the ideal 4):
  a body's own pusher / sticky at the slot after its self-carry slot touches both the body and its successor.
  Corner 15 cells (drop the own-carry connector) = load 21 but disconnects the own-carry pad; the predecessor cannot
  take the carry (its pad would touch the next slime body).
- ~11:08 why the push-then-pull 12-ring stops at PL22 (sim trace: only 9 actions move 22 blocks, all corner pulls;
  every other push <= 20):
  - per lane run of a class-r body (moving r+3, r+4, r+5, r) the possible carriers are r+3: pred / succ, r+4: pred /
    self, r+5: succ / self, r: pred / succ.  In a chain the predecessor cannot reach the lanes (NOSELF: "no candidate
    carries X0Pa@4"), so every body self-carries at r+4 / r+1 and the successor carries at r+5, r (and r+3 / r+2);
    a self-carry pad touches again in the next slot (the body moves twice in a run) -> 6 riders on 2 of 4 moves.
  - with 6 riders a body must stay <= 15 cells.  Middle / end bodies are 13-14, the corner (closure at distance 2)
    needs 2 connectors -> 16.  Layout 27 (lanes of the predecessor swapped) gives a 15-cell corner (load 20) because
    the predecessor's E-role duty moves to the middle body, which then grows to 23-24 (load 30).
  - contact offsets XS (12 variants on layout 0): corner always 16; best 16/13/13 (xs 0,-1,-2), load 22.
  - layouts 3, 6, 9, 25, 26: 16/14/14 load 22; 15, 18, 21, 27: 23-31; 12, 24: no first routing.
  - ~11:13 free core glue (gen2 CORE=rb: only contacts, pistons and RBs fixed; core glue routed): whole segment at
    cap 16 / 15 times out or is UNKNOWN in 5 s; corner type alone at cap 15 is INFEASIBLE for OWNR 2 / 3 (NEAR 1-2,
    XR 2-3, 0.5-2.4 s).  The 16-cell corner is not caused by the Unit A core column.
- ~14:15 corner trim + split-lane rings (ptp/carriers.py, show12.py, chainL.py, chainM.py; split/ringA.py, ra.py):
  - who may carry what at the corner (carriers.py, core-only design): X11P@2 and X11Q@5 only X0; X11Q@2 and X11P@5
    X0 or X10; X0's own pushers at f+3 X0 or X11 (X11 only through X0's S column, which X1 uses: same material).
  - hand trim (corner.py 'X0:-(-2,-2,1);X0:-(2,-2,1);X0:G(3,-1,1)'): corner 15 cells, load 19, connected, if X10
    takes X11Q@2 and X11P@5.  X10's type then needs 16 cells and load 24 even unconnected -> no gain.
  - load cap 21 on the corner + middle type (rip12m MAXLOAD, new route(maxload=)): INFEASIBLE (OWNR 2), UNKNOWN
    (OWNR 3); unconnected the ring routes at 12 cells / load 18, so connecting costs the 4.
  - tight closure (successor's core on the predecessor's free column at every link) is impossible for rot90 with 3- or
    6-body segments, rot180 with 6 (DC <= 2) and mirror rings (chainL.py / chainM.py); all 200 rot90 layouts with 3-
    and 6-body segments have the same corner (corner core 2 from the pred's free column, 3 from both pred lanes).
  - split-lane rings (ringA.py: pads next to K reach the neighbours' lanes; REACH 3): 215 rot180 12-rings with
    full class+material symmetry; unconnected 12 cells / load 18 (same as the chain), connected UNKNOWN in 5 s.
- ~14:27 contact offsets with the corner's forced carries off the redstone columns (ptp/relx.py): seen from its
  successor, a predecessor's forced runs (f+5, only the successor) sit at relative x a, a+4 and the optional ones
  (f+2) at a-1, a+3; a = -2 puts the forced cells next to K ext / K@2, a = -1 puts them on the RB columns.  The three
  links' a sum to -5 for every XS (the offsets cancel around the class cycle), so one link in three is always bad.
  XS 0,0,-1 (corner a = -2): first routing now works (was a 5 s timeout); descent gives 16 / 14 / 13, load 22
  again, or (q1.pkl) corner 15 / load 20 with the middle type at 20 cells / load 27: the corner then drops its
  S@0 / S@1 cells and the middle type has to carry the end type's optional sticky runs from 3 lanes away.
  Load cap 21 on corner / corner+middle / corner+end: no route in 5 s.
- ~14:36 open push-then-pull chain driven by towers (chainx/cx.py, cxr.py, cxrip.py): the head needs nothing from
  a predecessor, but a run fired at f must be carried in f+5 by a body that moves at f-1 and rests at f, so the
  tail's two runs (fired tail+1 / tail+4, different parity) need one even- and one odd-window tower (like Unit A).
  Contact offsets can make every link good in an open chain (a = -2: xs_succ = xs_pred, +1 at the class-0 link).
  3 plates: 11 / 14 / 13 cells, loads 13 / 20 / 18, towers 5 (load 7); 4 plates 11 / 14 / 14 / 13, max 20, towers
  7 / 13.  Load cap 19: no route.  So a push-then-pull link costs 14 cells + 6 riders = 20 also without closure:
  the successor carries the predecessor's forced (f+5) AND optional (f+2) runs plus its own run (the pred-pred is
  3+ lanes away).  Not banked (Unit A clamps a plate at load 8 with the same two towers).
- ~14:42 tight chains are straight (ptp/tight.py): from any start, every chain of k tight links (successor's core on
  the predecessor's free column) ends exactly 3k from its start core (every link is a knight step in one fixed
  direction family), so no tight chain closes, with or without symmetry; a closed ring needs loose links where it
  turns, and the rot90 corners (core 2 from the pred's free column) are the cheapest found.
  Corner accounting (16 cells): core column 5 + contacts 2 + K ext 1 (own pushers' f+3 carry) + 4 cells in the
  pred's free column + 4 connectors; the pushers' redstone block at x0-1 cuts K ext off the core glue, so K ext and
  the back group of free-column cells need their own path (2-3 connectors) whatever the order.  Pusher power can
  only come from the body's own RB or an observer on a class r-1 body (slot_closure.py), which at the corner is
  across the gap; replacing the pushers by a second pull per pair (pull@r+1 fired r, power ob on the successor)
  needs a third / fourth lane.  So PL22 is the floor of the push-then-pull ring template.
- ~14:48 **PL20: tight push-then-pull ring with touching lanes** (ptp/tightR.py, chainL.py RELAX=1, chainF4L3r.json):
  the "lanes of different bodies never touch" rule in chain6.py was my own caution, not a physical rule (pistons do
  not stick to pistons; the checker counts the extra riders / touch errors).  Without it tight chains can turn:
  tight 12-rings exist (tightR.py 12: 500+ in 2.5 s; 6-rings with SEP 2), and rot90 rings of 3-body segments close
  at distance 1 (chainL.py 4 3 with RELAX: 384 layouts).  Layout 0 (CHAIN=chainF4L3r.json), XS 0,0,0, pipe90x.sh
  (flow routing + rot90-tied descent): bodies 13 / 14 / 14, model load 20, checker clean, connected; sim 3.333 bps
  from all 6 start slots at PL20, fails at PL19.  bank_add: 80/80 at PL20 ->
  **flyers/bank/pl20/push_pull_mmwmmw_tight12.flyer** (strict closed mmwmmw loop, 12 bodies, rot90-symmetric
  geometry; was PL22).  Pickle ptp/pl20_tight.pkl (not committed).
- ~14:50 why the tight ring sits at 13 / 14 / 14 (cell accounting, pl20_tight.pkl): body = core column 5 (RB x0-1, G
  x0..x0+2, RB x0+3) + contacts 2 + K ext 1 (own pushers' f+3 carry at rel -2) + cells in the pred's free column at
  a-1, a, a+3, a+4 (forced f+5 + optional f+2 runs).  The RB at x0-1 cuts K ext off the core glue, so the free
  column also needs a path K ext -> S@-2 -> S@-1 -> S@0 -> K@0.  a = -1 needs S{-2,-1,2,3} + S@0 = 5 -> 13 cells;
  a = -2 / -3 / 0 need 6 -> 14; a = 1 needs 8.  The three a's of a class cycle sum to -5 (12 links: -20), so at
  most 8 of 12 links can be a = -1 (with 4 at a = -3): some body keeps 14 cells + 6 riders = 20.  PL19 needs a
  14-cell body with 5 riders or a cheaper K ext link.
- ~15:06 PL19 on the tight ring - fails (ptp/riders.py, touch.py, rip12m DUMP / MAXLOAD, r12.py MAXLOAD, gen2 RBS):
  - XS sweep on layout 0 (sweep_t.sh 0, sweep_t0.log): best cells 13 / 14 / 13 (xs 0,1,0), max load 20 for every
    XS that routes; 0,1,-1 gives 21 / 23 / 14 (load 29); six XS give no first routing.
  - every body has two 6-rider slots (class c: c+2 and c+5): own run at f+4 (K ext + core G at x0+2: once the body
    carries its own pusher at f+3 the relative position stays the same at f+4) + the pred's forced f+5 run + the
    pred's optional f+2 run.  The unconnected minimum is 12 cells / 18, and with a load cap 12 cells / 17 (5
    riders, u17.pkl: pistons split between bodies, 4 glue components), so connectivity is what costs the 1-2.
  - MAXLOAD=19 rips (connected, 5 s): 14-cell type alone INFEASIBLE (full core: OWNR 2 / 3; free core CORE=rb:
    OWNR 2 / 3 with NEAR 1-2, XR 1-2); type pairs (1,2), (0,1) and all three INFEASIBLE at OWNR 2, UNKNOWN at OWNR 3.
    Routing from scratch with MAXLOAD 19 (r12.py) or with free core glue: UNKNOWN in 5 s.
  - who could take a rider off the 14-cell body: the pred-pred carries the pred's f+2 run only where its lane touches
    the pred's lane; in all 200 rot90 tight layouts that happens at exactly one link per segment and for one lane
    (lane-adjacency signature, 3 rotations of one pattern), while both 6-rider slots use the same two S cells (the
    P run at c+2 and the Q run at c+5 sit at the same relative x), so one slot stays at 6.  Carrying own pushers at
    f+3 by the pred (no K ext) lands on the pred's 6-rider slot.
  - pushers' RB moved from K@x0-1 to the free column S@x0-1 (gen2 RBS=1, K@x0-1 glue would join K ext to the core
    and make every link 13 cells): the RB drags the successor's core (S is next to the successor's K column).
- ~15:11 the ideal carry plan (rider law: E = class c-1 carries a run at f+2 / f+3, C = class c+1 at f+4 / f+5, owner
  never, 4 riders) needs E pads on the successor's lanes; the tight ring has only C pads (successor's core on the
  pred's free column) and self-carry (K ext + core G at x0+2), hence 6.
  - E+C lattice (ec/lat.py): if every body's core column touches the pad columns S of the bodies it carries (C and E
    pads with no connectors), K's two foreign neighbours are S's and S's two are K's.  Exhaustive DFS: no finite
    cluster exists (every branch dies by 7 bodies, 0.0 s).  So E pads always need connectors; in layout 0 the
    successor's lanes are 2-3 cells from anything the pred owns (only the two common laterals K, S of a lane pair
    reach both lanes) -> about 5 cells per lane, worse than the 2 extra riders.
  - relief by an extra body (tower): an optional f+2 carry of class-0 runs must come from a body that moves at f+2
    and rests at f+3 (class 1) or carries f+2 and f+3 (class 2); every ring body of those classes is at 6 riders in
    that slot.  A new class-1 tower's own forced f+5 carries land on class-2 bodies in their 6-rider slots (same
    timing as the ring), so it needs its own tower chain: no gain without a non-mmwmmw front.
- ~15:17 cost of the ideal (E-pad) body on tight links, by hand: core 5 + contacts 2 + C pads in the pred's S at a,
  a+4 with their joins (4 for every a: one of the two never sits beside core glue) + E pads on the successor's S
  (2 pads, 4 apart in x: at most one can touch the core column, the other needs a 3-cell run along x) -> >= 17 cells;
  riders 4 + 1 (own sticky beside core G at x0+2; dropping that G costs 3 cells) = 5 -> >= 22.  Self-carry (K ext)
  is cheaper: the tight ring's 14 + 6 = 20 is the floor of this template family WITH A FIXED 5-CELL CORE (superseded ~15:31: free core glue gives 13 + 6 = 19).  Moving one of the 6 riders
  elsewhere: own sticky at f+3 -> pred's 6-rider slot; pred's optional run -> successor (its 4-slot becomes 6 and its
  next slot 8); pred-pred -> one lane at turn links only.  XS 0,1,0 variant (13/14/13): sim 200 blocks in 600 ticks from all
  6 slots at PL20 with 216 blocks (banked one has 220); not re-banked.
- ~15:21 rider bookkeeping per slot (class c body B, its 6-rider slot c+2): moving bodies are only B (6-slot) and
  its successor C (4-slot); pistons on the move are the pred's runs fired c (f+2) and c+3 (f+5), B's own (f+4) and
  C's (f+3) = 8 pistons, carried 6 / 4 now (B's own run is touched by both).  Any piston moved from B to C at c+2
  stays on C at c+3 (both move, same relative x), which is C's 6-rider slot.  Without K ext the own pusher's f+2 /
  f+3 carry goes to a class c-1 body (E role); bookkeeping: load = cells + 4 + own (2 with K ext, 1 without)
  + 1 if the successor has no K ext, cells without K ext 12 (a = -1, 0) / 13 (a = -2, -3) -> 18 / 19 if nobody has
  K ext.  Geometry kills it: the carrier cell has to sit in the successor's K column at x0-2 (the only cell next to
  both pushers), and the pred reaches it only through its own S column, where the successor's pads are (a = -1) or
  where the pred touches its own lanes, plus a 2-cell detour around its lanes.
- ~15:26 **PL20 as a 6-ring (2-fold):** tight 6-rings exist once same-material bodies may sit 2 apart (tightR.py 6,
  RELAX lane rule, SEP=2: 2000 in 0.4 s) and every one found is centrally symmetric (rot180 about K0 + K3 maps X_i
  -> X_{i+3}).  ptp/ringgeo.py lets r12.py / rip12m.py / pipe90x.sh take RINGJ=tightR_6.json (bodies 3..5 rebuilt as
  images, rot180 tie).  Rings 0-2 x XS 0,0,0 / 0,1,0: 13/14/14 or 13/14/13, model load 20, checker clean, connected
  (ring 2 xs 0,1,0: 20/13/13, load 27; xs 0,-1,0: no first routing).  Ring 0 xs 0,1,0: sim 200 blocks in 600
  ticks from all 6 start slots at PL20, fails at PL19; bank_add 80/80 -> **flyers/bank/pl20/push_pull_mmwmmw_tight6.flyer**
  (6 bodies, 108 blocks, half the 12-ring).  Rebuild: RINGJ=tightR_6.json SFX=six bash pipe90x.sh 0 0,1,0.
- ~15:33 **PL19: the "floor 20" above was wrong.**  The cell accounting fixed the core column at 5 (RB G G G RB); with
  free core glue (gen2 CORE=rb: only contacts, pistons and RBs fixed) the core G at x0+1 is redundant whenever the
  body's pad column in the predecessor's S already runs beside x0..x0+2 (pads S@0, S@1, S@2 join K@0 and K@2), so the
  a != -1 bodies also drop to 13 cells: every body 13 cells + 6 riders = 19.  Found on the 6-ring (smaller CP-SAT):
  ring 2 of tightR_6.json, xs 0,0,0, CORE=rb OWNR=3 NEAR=2 XR=2 MAXLOAD=19 FIRST=1 rip of all three types (4.7 s; the
  same call times out at 5.1 s about half the time, run 5 of 6 saved).  Then the 12-ring: p90t_0_0_0_0 rip type 2
  then type 1 with the same env (one type at a time; all three at once is UNKNOWN in 5 s).
  - 6-ring pl19_six.pkl: bodies 13/13/13, model load 19, clean, connected; sim 200 in 600 ticks from all 6 start
    slots at PL19, fails at PL18; bank_add 80/80 -> **flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer** (106 blocks).
  - 12-ring pl19_t12.pkl: all 13, load 19; same sim; 80/80 -> **flyers/bank/pl19/push_pull_mmwmmw_tight12.flyer**
    (212 blocks).  Strict record now PL19.
  - PL18 on the 6-ring: MAXLOAD 18 rips (CORE=rb) of each type and of all three INFEASIBLE at OWNR 2 / 3 (0.4-3.7 s).
- ~15:37 PL18 bookkeeping.  A piston fired by class c at f rides f+2..f+5.  Its forced carriers are class c+1 in f+5
  (a 6-rider slot for that body) and class c+1 also in f+4 (the same relative x, a 4-rider slot).  Its options are:
  (i) E role: class c-1 carries in f+2 (4-slot) and f+3 (6-slot), so the piston costs 2 six-slot carries;
  (iii) the tight ring: class c+1 carries in f+2 (6-slot) and the owner in f+3 / f+4 (6-slot in f+4), so it costs 3.
  13 cells at PL18 needs <= 5 per six-slot, i.e. <= 30 six-slot carries per class triple of 12 pistons, so at least 6
  pistons must take the E role.  One pusher per body by E is not enough.  E for a pusher means a pred cell in the
  successor's K column at x0-2 (the K ext spot), which sits x-adjacent to the successor's pusher RB at x0-1 in f+3
  (a drag).  The lane cell behind the pusher is reachable for one lane only.  Hand count of a 13-cell body (contacts 2,
  RBs 2, K@0, K@2 (own sticky), K ext (own pusher), pads a-1, a, a+3, a+4, and 2 joins: K ext group -> K@0 around the RB,
  K@0 -> K@2) gives no 12-cell body.  Sweep of distinct 6-rings with MAXLOAD 18 running (sweep18.sh, 216 rings up to
  rotation / mirror / relabel; the pred-pred touches one lane at 2 links in every one of them).
- ~16:10 PL18 sweep (ptp/sweep18.sh 0 40, sweep18_0_40.log): the first 40 of 216 distinct tight 6-rings x XS 0,0,0 / 0,1,0.
  56 rings route (pipe90x: 43 at load 20, the rest 23-28) and 24 get no first routing.  The free-core MAXLOAD 18
  rips of all three types: no save, 51 of 73 INFEASIBLE inside the 4.8 s budget, the rest timed out.  Tight 3-rings do not exist
  (tightR.py 3, SEP 1-3).  PL18 stays open: it needs E-role carries for half the pistons (see ~15:37).
- ~16:11 E role for pushers by the lane cell behind them: a cell of B (class c) in the successor C's lane at rel_C -4 /
  -3 (B and C move with period 3 relative to each other, so one cell per lane serves both of C's runs) pushes
  C's pusher in f+2 / f+3, rests away in f+4, and never touches it in its fire slot; physically fine.  Bookkeeping
  per body: own pusher self-touch -1, the pred's optional pusher -1, the successor's pusher +1, so a 6-rider slot
  drops to 5.  But B reaches C's lanes only through its own S column (S_B@x0 beside its contacts) -> hub in C's K
  column -> one cell per lane: 4 cells, and B drops only its K ext, so the body is ~15 cells + 5 = 20.  Not built.
  The rest of the 216 distinct 6-rings are swept in the background (sweep18.sh 40 216).
- ~18:02 PL18 sweep finished (sweep18.sh 40 216, sweep18_40_216.log).  Over all 216 distinct tight 6-rings x 2 XS:
  218 of 432 route (168 at load 20 after descent) and 214 get no first routing.  Of 332 free-core MAXLOAD 18 rips, none saved: 157
  were INFEASIBLE inside the budget and the rest timed out.  No PL18 from the tight 6-ring family with this template.
- ~18:03 E-role candidates for the router (gen2 EREG=1: cells in the successor's lanes, its K column and the body's own
  S column at any distance, otherwise OWNR): on pl19_six, free core + EREG + MAXLOAD 18 is INFEASIBLE at OWNR 2
  (NEAR 3, XR 3, 3.2 s) and UNKNOWN at OWNR 3.  Unconnected with the same candidates the minimum is 10 cells / load 16, so
  connectivity costs 3.  The 12-ring (pl19_t12) also fails: single-type MAXLOAD 18 rips are INFEASIBLE or UNKNOWN.
- ~18:04 The unconnected optimum (u16.pkl, load 16) has 10 cells: contacts 2, RBs 2, K ext, K@2 and 4 pads.  It drops K@0
  (the contacts' link) and the two joins, keeps 6 riders and uses no E cells.  This matches the hand count (13 = 10 + K@0
  + 2 joins), so with this template PL18 needs a 12-cell body, i.e. contacts that link without K@0, or riders
  that the router cannot reach.
- ~18:08 Can a 12-ring give every body an E-role lane (5 riders everywhere)?  tightR_12.json (RELAX SEP 2, 3000 rings,
  3.8 s): per ring, count the bodies with a lane cell adjacent to the predecessor-class body's P/Q/K.  Signatures:
  4 of 12 (rot180-symmetric) 960 rings, 4 (not symmetric) 768, 6 (not) 1016, 8 (not) 256; never both lanes of a body,
  never all 12, no rot90-symmetric ring.  So the E route gives at most 8 bodies a 5-rider slot and the other 4 keep
  6 riders: no ring-wide PL18 from E adjacency in tight rings.
- ~18:18 Carry segments (tools/segs_of.py).  A piston (fire f) is frozen at f, f+1 and moves at u = 2..5.  Its carrier
  keeps a constant offset to it only while both move or both rest, so the possible contact segments are: owner
  O{3,4} (any owner contact at u3 persists to u4), successor S1{2} and S2{4,5}, predecessor R1{2,3} and R2{5}.  The PL19
  rings use O+S1+S2 for all 24 pistons (S1 = pads at a-1 / a+3, S2 = pads at a / a+4, O = K ext / K@2), so u4 is
  carried twice and the riders are 4/6/4/6.  Exact covers exist: {O,S1,R2} or {S2,R1} for every piston gives 4/4/4/4
  (PL = cells + 4), and switching only the stickies (or only the pushers) to {O,S1,R2} gives 4/5/4/5.  Every one of
  them needs predecessor carries (R): a body cell touching its successor's pistons.  In all 216 distinct tight
  6-rings, 4 of 6 bodies have one lane next to one successor lane and none has more, while an R carrier
  must reach both successor lanes (one S column pad serves both runs, so dropping S2 for one run drops it for both).
  So in tight rings R costs >= 2 bridge cells per body, which is more than the rider it saves.  This is why the
  template stops at 13 + 6.
- ~18:20 Column argument for the push-then-pull template.  Only two columns touch both lanes of an owner: its core column
  K and its free column S.  The carrier positions relative to the owner (pusher side; the sticky side is the same
  shifted by +4), at the starts of u0..u5:
  O = -2 static; S1 = -2,-3,-3,-2,-3,-3; S2 = -2,-2,-1,-2,-2,-1; R1 = -2,-2,-3,-2,-2,-3; R2 = -1,-1,-2,-1,-1,-2.
  K holds the owner's RB at -1.  S2, R1 and R2 reach -2 while their body moves and the owner's RB at -1 is next to
  them (drags_moving_source), or they sit on -1 itself.  So only O and S1 fit in K.  In S, S1 / S2 / R2 never
  share a cell at the same time, but R2 is a predecessor cell next to a successor cell (S1 at u0, u3), so the
  predecessor and the successor would need different glue.  That fails in a 6-ring: bodies o and o+2 alternate
  around an odd cycle.
  R1 collides with S2 and is excluded from K, so the 4/4/4/4 cover {S2,R1} has no home.  {O,S1,R2} (also 4/4/4/4)
  needs a 12-ring with SSHH glue and a predecessor cell in every successor's S column.
  The S2 pad at -1 is also the cheap join from K ext to K@0 (PL19: pad (-1,0,0) + (0,0,0)), and without it K ext
  must reach K@0 around the RB through K's fourth column (3 cells).  That gives about 16 cells, and 16 + 4 = 20 > 19.
  So the template's best is 13 + 6.  PL18 needs a different power layout (the RB at K@-1 is what splits K ext from
  the contacts) or carriers that touch one lane (one cell per run).
- ~18:24 Push-push instead of push-then-pull (ptp/segcover.py enumerates covers from the carrier rule alone).  A body
  pushed by A at c+1 and by B at c+2 (A', B' at c+4, c+5) gets 5/5/5/5 from owner + successor carriers only.  The A
  pistons use the same segments as before.  B uses O{2,3}, O{5} and S{3,4}.  But B sits at -1 at the starts of
  both c+1 and c+2, so any owner RB that powers it at c+2 also powers it at c+1.  B needs a successor RB (the
  successor rests at c+1), and that RB swings onto the cell beside B's contact, where the moving owner glue drags it.
  A1/A2 and B1/B2 also collide in a shared lane, so each lane holds A + contact + B' + contact (4 contacts, core
  column -2..+4).  The estimate is >= 15 cells + 5, so not pursued.
- ~18:30 Pushers powered by a neighbour's RB, so that K@-1 becomes glue and the body drops to 12 cells (K ext..K@2
  contiguous, no pad-column join).  The RB must sit in S at -1 when the pusher fires.  Relative to the owner, a
  successor cell runs -1,-2,-2,-1,-2,-2 (u0..u5) and meets the P pusher at -2 at u1 and u4.  A predecessor cell runs
  -1,-1,-2,-1,-1,-2 and meets it at u5.  Either way the pusher gets power in a slot where it must stay retracted.  A
  per-lane RB in a lane's outer column needs its own attachment cell: +2 cells.  So the pushers keep their own K@-1 RB.
- ~18:29 Re-audit (scripts/bank_add.py --dry-run --limit 19) of both PL19 bank flyers: 3333 blocks in 10000 ticks,
  0 extension failures (6-ring 20000 / 12-ring 40000 extensions), ledger and catalogue unchanged.
- ~18:30 Hybrid cover: the pushers carried successor-style {O,S1,S2} and the stickies predecessor-style {O,R1,R2}
  give 5/5/5/5.  The pads do not collide: successor pads sit at -3..-1 in the owner's S and predecessor pads at
  +1..+3, two apart at their closest.  But every body then needs pads in both S_pred and S_succ.  K has only two free
  neighbours, and no grid layout puts S_pred and S_succ next to the same K (tight link K_succ ~ S_B forces
  S_succ at distance >= 3 from the predecessor's free K neighbour as well).  A bridge needs >= 2 cells: >= 15 + 5.  A 13-cell hybrid would need a
  bridge that also replaces a join.
- ~18:33 Bridge-free hybrid layouts do not exist (hyb/hring.py DFS: none at N = 6, 9; N = 12 times out, so here is a proof).
  Bridge-free means every K touches S_pred and S_Y (Y of class +1), and every S touches K_succ and some K_{Y'}.
  Take a block A: K (0,0), S (1,1), lanes (1,0), (0,1).  The two K neighbours of S_A are (2,1) and (1,2).  Each of them
  must keep (1,1) on a free side, and its other free side must be an S.  That forces the blocks B: K (2,1), S (3,0) and
  C: K (1,2), S (0,3), plus a block D: K (3,3), S (2,2) whose S touches K_B and K_C.  So K_B and K_C each touch exactly
  S_A and S_D.  Since A and D cannot both have two successors, either pred(B) = A, pred(C) = D (then Y_B = D, Y_C = A)
  or the mirror.  Then class(B) = A+1, class(D) = B+1 = A+2, class(C) = D+1 = A, and Y_C = A needs class(A) = C+1 = A+1
  (mod 3), a contradiction; the mirror case is the same.  So the hybrid always pays a bridge.
- ~18:34 With one bridge cell (in K's second free column N, next to K@2 and to S_Y) the hybrid body is contacts 2, RBs 2,
  K ext, K@0, K@2, two pusher-side pads in S_pred, two R pads in S_Y, the bridge, K@1 and the pad-column join:
  14 cells + 5 riders = 19.  That ties PL19 and does not beat it.
- ~18:35 Lower-bound summary for push-then-pull rings with owner + successor-type carriers only.  Every O/S cover is
  {O,S1,S2} (5 carries), so the class-average riders are 4/6/4/6 and some body has >= 6 riders in a 6-slot.  PL18 then
  needs a 12-cell body.  But K ext, K@0 and K@2 are forced, and so are the contacts, 2 RBs and 4 pads (S1/S2 x pusher and
  sticky side; another class-c body cannot reach the predecessor's S).  The RB at K@-1 cuts K ext off, and K@1 is a gap,
  so 2 joins are forced too: 13.  Below 19 you need predecessor-type carriers, and those cost >= 1 bridge (hybrid
  14 + 5) or collide with the RB.  PL19 is the floor of this family.  It is not a floor for other mechanisms: push-push
  and pull-then-push need a third-party RB, and helper bodies are the open question for the user.
- ~18:36 The PL19 6-ring with its file push limit patched to 18 (byte 16) fails all 80 samples of the bank audit
  (scripts/bank_add.py --dry-run --limit 18), so 19 is its exact push limit.
- ~18:37 Can one RB power two bodies?  B's pusher RB at K_B@-1 can also power body Z's sticky only if Z has the
  same class and sits 4 behind, with a lane in K_B's fourth column (checked over all class differences and offsets).
  Z then drops its RB@3: 12 cells.  But a cycle of same-class bodies, each 4 behind the next, cannot close (the
  offsets add up to -4k), so not every body can drop a cell.  The other way round (Z's RB@3 powering B's pushers)
  needs the RB in K_B or S_B.  K_B would put B's sticky and Z's pusher on the same cell, facing opposite ways, and
  S_B@-1 is the S2 pad cell.  No PL18 from shared RBs.
- ~18:38 Link-orientation lemma.  A ring link A -> B is either forward (B's pads in S_A, B carries A: S-type) or backward
  (A's pads in S_B: R-type), never both (K_B ~ S_A and K_A ~ S_B do not fit in the grid).  Every body needs a
  foreign carrier for u2 and u5, so each of the n links must carry a different body, which makes all links
  forward (tight ring, 4/6/4/6) or all backward (6/4/6/4).  Alternating directions leave half the bodies uncarried.
  Balancing therefore needs extra links between bodies that are not ring neighbours, i.e. the hybrid layout, which is
  impossible without a bridge (~18:33).  Mixed runs (push-pull + pull-push, push-pull + push-push) give 6 at best with
  one-sided carriers.
- ~18:39 The last bridge-free attachment fails too.  Y's R pads in S_o could hang on Y's own S-type pads in S_W
  (W = pred(Y), class o+1) if S_o ~ S_W.  But an S has only one free side besides K_succ, so S-S contacts pair up
  (S_W's partner is S_o).  W needs its partner to have class W+1 = o+2, while o has class o: a contradiction mod 3.
  So predecessor-type carriers always cost a bridge.
- ~18:40 Every body on {O,S1,R2} (4/4/4/4) with one bridge: K ext, 2 RBs, K@0, K@1, K@2, contacts 2, S1 pads 2,
  R2 pads 2 and the bridge.  Without the S2 pad, K ext's join around the RB costs 2 (S_pred@-1 and @0).  That is
  15 cells + 4 = 19 again.  Every variant found so far (tight 13+6, hybrid 14+5, {O,S1,R2} 15+4) lands on 19.
- ~19:16 ptp/FLOOR.md collects the PL19 floor argument.  Helper bodies (for the user's ruling), from the average bound:
  every body needs about one piston per move (a push-then-pull pair gives 2 moves), and every piston needs >= 4
  carries (5 with owner + successor covers).  So riders per move average >= 5 whatever helpers are added.  Helpers
  cannot lower the average.  They can only absorb the 4/6 imbalance: PL18 with 13-cell ring bodies needs every ring
  move at exactly 5 riders, and the 6th rider of each 6-slot must go onto a helper with <= 18 - (its riders) cells.
  A class-c helper is just another mmwmmw body (4 pistons, RBs, contacts, carriers), so it starts at >= ~10 cells
  and must carry ~8 riders.  That is plausible only as a reduced body without pads.
- ~19:17 RB as the contact (to remove the K@-1 split): put an RB at P@0 / Q@0 in front of each pusher, which fires
  only at u0 because the pusher reaches -1 only then, with glue at P@1 / Q@1 behind it.  The pushed RB pushes the
  glue, and the pulled glue drags the RB.  But the sticky then pulls the glue at x=1, so it sits at +4, and K needs
  -2..+3 plus an RB at K@4: 2 RB contacts + 2 glue + 6 K + RB + 4 pads = 15 cells.  Worse than 13.
- ~19:22 Extension n4_22 (Unit A4, plates/unitA4.py, run_unitA4.py; published with `python publish.py n4_22`).  It applies
  the power-timing lesson of the ring to Unit A.  The 4-cell plate (contacts, core cell, pushers' RB) is moved by
  n4_15's towers, and each sticky gets power from a 2-block prescribed power body (PA wmwmmm, PB mmmwmw, found by
  enumerating all 15 four-move words; only the plate's own word serves both stickies).  Checker clean, 80/80 both
  orders, plate load 4 in every move (n4_15: 7-8), towers 7, power bodies 2.
- ~19:25 Class-count argument (ptp/FLOOR.md section 5) replaces the rough helper estimate of 19:16.  Let class k have n_k
  bodies, all with {O,S1,S2} covers.  In slot c+2 the class-c bodies carry 2 n_c own riders plus 4 n_{c-1} from class
  c-1, so their average is 2 + 4 n_{c-1}/n_c.  The three ratios multiply to 1, so some class averages >= 6, and a
  6-rider body needs its 4 pads (13 cells).  Extra mmwmmw bodies cannot reach PL18; only other words or R carriers can.
- ~19:26 Power-body trick (n4_22) on the other plates, checked from their bank notes before building anything:
  n4_21 already has it (its tower stickies are fired by observers on the P1 / P4 power towers, plates 15 instead of 19).
  n4_19's plate load 14 is the 7-cell path joining the pushed and pulled contact groups around the piston lanes.  Its
  one RB is also that path's corner cell, so removing the RB saves nothing.  n4_17's max load 15 is set by Q (13-14)
  and the towers (12-14).  Power bodies would cut only P (13), so the max stays at 14-15.  No rebuild; n4_22 stays
  the power-body example.
- ~19:28 Rods (sim.rs power stage: a stationary rod hard-powers the solid it faces, and hard-powered glue powers every
  adjacent piston).  K@-1 could then be glue, powered by a rod beside it, so K ext joins K@0 directly.  But the RB
  becomes glue + rod, and K@1 is still needed for the pad gap, so the body stays at 13 cells.  Hard-powering an
  existing cell does not work: K@2 touches the stickies at u3/u4 (misfire), and pads have the third-party timing.
  Added to FLOOR.md section 4.
- ~19:34 Extension n4_23 (ringcell/build.py, published with `python plates/publish.py n4_23`): one body of the PL19
  tight ring as a fixture.  Subject B14 + its 4 pistons; the rides on successor B17 (slots 2, 5) are prescribed.
  The predecessor B12's 4 pistons stay as passengers.  First try without B12's power: 0/80, because B7 never fired,
  was not frozen at slot 3, and B14 dragged it.  B12's two RBs were then added as prescribed power inputs.  That gave
  before 80/80 and after 0/80: at slot 3 B12 and B14 move together, and in after order B14 takes B5 / B23 first, so
  the prescribed ride fails.  Leaving that slot natural gives 80/80 in both orders.  Loads 17 / 19 / 17 / 19.
  publish.py now matches drive lines per port cell (two ports shared a (y, z)) and accepts partially prescribed
  inputs (`partial=True`).
- ~19:35 Prepared for the user's ruling on front bodies: carry segments of a push-then-pull piston for every helper
  phase (piston frozen u0, u1).  wmwmmm helpers give {3,4,5} (rests u0,u2), {2,3,4} (u1,u5), {2,3}+{5} (u0,u4),
  {2}+{4,5} (u1,u3), {3}+{5} (u2,u4), {2}+{4} (u3,u5).  mmmmww helpers give longer runs, up to the full {2,3,4,5}
  (rests u0,u1: that is an engine carrying the piston, which is what the user ruled out).  So a wmwmmm helper with
  rests u1,u5 plus anything covering u5 carries a piston without the ring.  Ring bodies would keep only O
  (2 riders per move) and drop the 4 pads: about 10 cells, load ~12.  The PL would then be set by the helpers, which
  need their own pistons.  n4_22 (plate load 4, towers carry everything) is the extreme case.  Not built: it only
  matters if such front bodies count.
- ~19:38 Odd-tick idea for the u4 race.  At B14's pull (slot 1) its own B9 / B27 are at u4 and carried by both B14 (O)
  and B17 (S2).  Whoever moves first takes them, so the load is 17 or 19 by order, and PL18 fails on owner-first
  orders.  Delaying B14's pull by one tick (sticky held powered at tick 2 by a B17 RB that moves at tick 2) would make
  B17 always first: load 17.  It fails on the S2 riders B7 / B25.  They ride that pull at u5 and fire at tick 4, but
  moved at tick 3 they are still moving in tick 4's power stage, so they get no power and the delay spreads.  Only
  the mv4 family (PL43-49) has odd-tick actions among 150 bank flyers scanned with flyer-ledger.  Added to FLOOR.md
  section 4.
- ~19:43 Extension n4_24 (Unit H, plates/unitH.py + run_unitH.py): an mmwmmw plate driven with no mmmmww body.
  The plate has Unit A's lanes and is moved by its own 4 pistons, powered by its own 2 RBs.  It carries them itself
  at u3, u4 (K ext + 3-cell bridge for the pushers, core cell for the stickies).  wmwmmm-class helper rods carry
  them at u2, u3, u5: H1 mwmmmw (rests 1, 5) for lane A, H2 mmwmwm for lane B.  The helper offsets come from the
  helper segment table (19:35).  Checker clean on the first try; 80/80 both orders.  Loads: plate 13 (11 + 2) in
  every move, helpers 6-8.
  Helpers cannot also power the pushers: H1's offset to Ap is the same at u5, u0 and u1, so an H1 RB would fire Ap
  a slot early.
- ~19:47 Can Unit H close without any mmmmww body?  plates/closure.py (slot-level drive / host / power test, < 1 s)
  finds exactly two feasible 3-body sets containing M0: the ring {M0, M1, M2} and **{M0, W15, W24} = Unit H's
  bodies** (plate wmmwmm + helpers mwmmmw / mmwmwm).  At 4 bodies there are 48 sets, e.g. {M0, M1, W15, W24}.
  For {M0, W15, W24} the helpers' run (moves 2-3-4 for W15) is push / pull / pull.  The second pull cannot share the
  first pair's lane (the second sticky's arm lands on the first sticky), so each helper needs two lanes (pair at 2 +
  sticky at 3) plus a push at 0, i.e. 4 pistons, 2 contacts, 2-3 RBs.
  Rider count with the best covers (helper pistons on the plate where possible): plate 5 per move, helpers 5-6.
  Estimated loads: plate 11 + 5 = 16, helpers ~6 rod + ~8 core cells + 6 riders = 20.  So it would not beat 19,
  and it has only one mmwmmw body (not a ring).  Not built; recorded as the minimal mmmmww-free 3.333 candidate.
- ~19:49 Extension n4_25 (Unit H2, plates/unitH2.py + run_unitH2.py) is Unit H with the pushers fired by observers
  on the helpers.  This is closure.py's `ob:W15` option for push@1.
  - H1's observer pulses at 1, 3, 4, 5, and its offset to Ap is 0 only at 1.  It is a honey-held observer at z = 1
    facing the lane.
  - The plate RB at K@-1 becomes glue, so the bridge goes: plate 8 cells, every load <= 10 (helpers 8-10).
  - Checker clean on the first try; 80/80 both orders.
  The same trick in the PL19 ring saves nothing.  K@-1 glue makes the body 12 own cells, but the observer must sit
  on a neighbour (the owner does not move just before its pushers fire).  So every body hosts one observer: 13 again.
- ~20:06 Correction: R2 (predecessor carry at u5) is invalid.  The contact persists into u0, and the predecessor moves
  at the fire slot (power.py offsets: piston - pred = 0 at f-1 and at f), so it can drag the unfired piston.  The only
  4-carry cover left is {S2,R1}, which has no home.  The floor is unchanged; FLOOR.md section 3 is updated.
- ~20:09 Closed Unit H2 attempt (closedH/closedH.py, 2-fold builder).  The skeleton is clean apart from power and
  carriers: n4_25 plus H1's two lanes (L1 = the rod line, pair fired 2; L2 at z = -1, push fired 0 + pull fired 3)
  and the images.  tools/slot_closure.py --assign gives a rider floor of 4 for all three bodies (all-pull hoppers),
  so riders are not the problem.  The helpers' power and contacts are:
  - Pushers: an RB in the rod would cut it.  The one place that powers both pushers only at fire is the helper's
    S column at x0-1, which costs RB + a joining glue cell.
  - Stickies: a sticky beside its own rod at its fire slot is touched by moving victim glue, so x0 >= 2.  Then an
    own RB at the stickies' fire cells costs 3-4 cells per helper, and H2 is too far away to power H1.  P's observers
    only reach y <= 1.
  Count: H1 = rod 6 + n4_25 observer 2 + contacts 2 + pusher power 2 + sticky power >= 4 = 16+ cells, then 4+
  riders: load >= 20.  This confirms the 19:47 estimate.  Dropped: it would not beat PL19 and is not a ring.
- ~20:11 Covers re-checked with R2 removed.  Uniform covers give 4/6/4/6, except {R1,S2}, which has no home.  The
  18:30 hybrid used R2, so it is invalid too.  Mixed covers that do help:
  - pushers {R1,S2} + stickies {O,S1,S2}: 4/5/4/5;
  - pushers {R1,S2} + stickies {O,R1,S2}: 5/5/5/5.
  Both need the predecessor's R1 cell in K at -2/-3, which the pushers' RB at K@-1 drags.
  Moving the pusher power elsewhere fails:
  - A predecessor observer in K@-1 touches the owner's K@0 at the start of c+2 / c+5, when only the owner moves.
  - An owner RB in S@-1 meets the S2 pad.
  - Contacts joined without K@0 cost +3 cells.
  Estimate for the 4/5/4/5 body: 13-14 cells + 5 riders.  Not built.  FLOOR.md section 3 updated.
- ~20:14 Two last checks.
  - Sticky side (stickies on {R1,S2}, pushers on {O,S1,S2}: 4/5/4/5).  R1 then sits at K@1-2 next to the stickies'
    RB@3.  A hard-powered glue cell at K@3 cannot replace the RB: it touches the firing sticky while its body moves
    (the predecessor's: it moves at the fire slot; the owner's own glue: a sticky has no victim exemption).  So each
    sticky needs its own facing observer, about 2-3 cells each.  Not cheaper.
  - tools/slot_closure.py --assign rider floors (slot level, valid carries only): ring {M0,M1,M2} 4 (it does not see
    the geometric "no home" of {R1,S2}); with helpers {mwmmmw, mmwmwm} added, 5; with one wmwmmm, 6.  Helpers add
    pistons, so they cannot lower the slot-level floor, only the cells.
- ~20:21 FLOOR.md section 2: the S2 position row was wrong (-2,-2,-1,...: no contact at u5); corrected to
  -1,-2,-2,-1,-2,-2 and added the pusher's own row (-1,-2,-3,-2,-2,-2).  Rule: successor cells move
  s,s-1,s-1,s,s-1,s-1, predecessor cells p,p,p-1,p,p,p-1.  Conclusions unchanged.  New check (section 4): an RB of a
  neighbour in the K column cannot replace the owner's K@-1 RB.  Moved blocks are "moving" only in the next tick's
  power stage (SIMULATION.md), so a carried pusher takes power at every slot start.  Predecessor RB: meets it at u0 and
  u5.  Successor RB: u1, u4, u5.
- **20:25 USER RULING: front bodies of other words MAY carry the ring's pistons ("100% yes, this is what I WANT you to
  do").**  This is now the main direction.  Engine-towed plates still do not count.
- ~20:44 **Extension n4_26 (hring/build_v1.py, run_v1.py): the PL19 ring at load 15 with helper carriers.**  Each
  ring body drops its K ext (own pushers u3-u4) and S1 pusher pad (pred pushers u2): 11 cells, still connected.  A
  pusher fired at f is then carried at u2-u4 by one cell of word rot(wmwmmm, f-1) (tools/carry_table.py: the only
  single-segment u2-u4 carrier outside the mmmmww class).  Eleven 1-2 cell helpers found by v1sym.py / fix1.py
  (checker-clean single cells, 2-fold images); two of them push their pusher from behind in its lane.  Checker clean,
  ring loads 11 + <= 4 = 15; extension contract 80/80 both orders at 15, fails at 14.  Helpers prescribed (sim loads
  <= 6).  Next: drive the helpers.  tools/slot_closure.py: the six wmwmmm-class words close alone (rider floor 4),
  and with M0-M2 added the floor stays 4.
- ~21:13 Driving the n4_26 helpers (closed flyer), first attempts.  Tools in hring/:
  - drive.py: backtracking search that gives one body a piston per move (push fired t, or a sticky fired t-1 on a
    new side cell 1-2 out), then carriers (1-2 glue cells on any body) and power (RB or observer, with an optional
    link cell).  Options: --budget, --xmax (victim cells behind x), --cap (max load).
  - grow.py grows a helper backward; merge.py / v2.py try to join same-word helpers.
  Findings:
  - Slot level: each wmwmmm-class word closes together with M0-M2 alone (slot_closure, floor 6).  The five words
    used close among themselves (floor 5); all six give floor 4.
  - A helper's 3-move run needs two pulls.  The stickies sit 2 ahead of a helper cell, which is inside the ring's rear,
    already full of ring pushers, so they need side cells 2 out (a sticky beside its own rod at its fire slot
    is touched by the moving rod).  Their carriers in the helper's two rest slots must come from other bodies that
    move then, and at the back only the ring and the other helpers are near.
  - h_X1Qa drives itself in the checker: 4 stickies, rod grown 4 back, 11 cells, own load 15.  But its pistons and
    carrier cells push ring bodies X1 to 17 and X2 to 20, so max load 20.  With --cap 18 there is no solution within 5 s.
  - Joining the two same-fire helpers (one on each side of the ring) costs 14-16 cells (v2.py: helper loads 20).
    Merging same-word helpers is also blocked by materials: the ring alternates slime/honey, and each 1-cell helper
    took the material its neighbours allow.
  - Count: 11 helpers x 4 pistons x ~2 rest-slot carries = ~88 rider-slots needed from other bodies, while the ring
    has 6 bodies x 4 moves x 3 spare riders = 72 at most below 18.  So helpers must carry each other's pistons, and the
    next design should place them in local groups whose words drive each other (closure-feasible groups), not one
    by one on the existing ring.
- ~21:16 Helper drive, more checks.
  - Global slot level (tools/slot_closure.py with the 6 ring words + the 11 helper words, --assign): **rider floor
    5**; every body can stay at <= 5 riders when hoppers may ride anything that moves.  So with 11-cell ring bodies,
    PL16 is not excluded at slot level.  What is missing is geometry.
  - No two helper words close as a pair alone, and the per-body pairs need the ring classes.  Three helper-only
    triples tried are not closable.
  - drive.py with --cap 18 on every helper (grown 2 or 4 back, victims anywhere): no helper finds a full drive within
    5 s.  Most exhaust their options in < 1 s, because the space behind the ring is full of ring pushers and of the
    other helpers' paths.
  So n4_26's helper placement (1 cell beside each pusher, chosen only for the carry) leaves no room for the helpers'
  own lanes.  Next session: choose helper cells and helper lanes together (a router like ptp/gen2 with helper
  bodies), or a ring layout with room behind each body.
- ~21:41 Helper drives after the sticky-frame fix (drive.py: a sticky pulling at slot 0 uses the next cycle's slot 0).
  - Capped sweep (cap 18, grow 2/4, 5 s each) on v1_s3: h_X0Qa, h_X3Qa (grown 4) and g_X2Qa drive themselves.
    h_X0Qa: 11 cells (rod back to x=-7 plus a bar in y), 4 stickies, own loads 11-15, ring still 15.
  - hring/sym.py copies a drive to its 2-fold image ((x,y,z) -> (x,5-y,2-z), X_i <-> X_i+3).  h_X0Qa's drive copied
    to h_X3Qa is checker-clean: sy1.pkl, 2 of 11 helpers driven, max load 15.
  - hring/acc.py accumulates drives (grow, drive, symmetrize).  Starting from sy1, no other helper drives at cap 18
    (all 5 s runs fail; drive.py now has a DFS carrier fix with --width and --plen, and the slot order --order).
    At cap 20, h_X1Qa and h_X4Qa drive: acc20.pkl, 4 of 11 helpers driven, max load 20 (ring X0/X2 at 19, h_X0Qa
    and h_X1Qa at 20).  g2_X2Qa, g2_X5Qa, h_X2Pa, h_X0Pa do not drive even at cap 20.
  - Why (hring/why.py, why2.py): every single slot has working options, but they exceed the cap: the helper
    pistons' carriers land on bodies that are already full.  h_X0Pa is boxed in: every side cell collides.
  - hring/tentacle.py grows a clean shortest path from a helper to x <= -6 (room for its pistons).  Does not help:
    out there no body moves at the slots the new pistons ride, so carriers fail at 3-4 slots, even at cap 99.
  - Half strip (only one of the two features removed): own34 (K ext only) or pred2 (S1 pad only) gives ring load 17
    with 12 single-slot carrier needs (one slot per pusher).  Ring-only repair (any 1-3 glue cells on ring bodies,
    hring/halffix.py): cap 18 fails in 0.1 s, cap 19 works (= the PL19 record again).  place.py puts 10 one-cell
    helpers; none of them drives at cap 18, with or without a tentacle.
  - Two strict rings carrying each other's pushers (hring/tworing.py: ring B = mirror/translate/time-shift of a
    half-stripped ring A, score = lost carriers the other ring supplies): at most 4 of 24 (own34, yz mirror,
    v=(0,7,-2), tau 0), 2 of 24 for tau 1, 2.  Dead end for a pure two-ring back.
  Conclusion so far: the drive cost of the helpers is the problem.  Each 1-cell helper needs 4 pistons, each riding
  4 slots, and the carriers have to come from bodies that already carry the ring.  Closed design so far: none.
- ~21:55 **Front power: the PL19 ring at load 18 needs only 12 redstone pulses from the front.**
  - Which single cell of a PL19 body can go (ring check per cell): the four K-column links are bridges (the body falls
    apart), the six carrier pads lose riders, the two RBs lose power only.  Dropping the **front RB** (the one beside
    both stickies) leaves 12 cells, every carrier and pad, and only 12 errors: 'power off' for the 12 stickies at their
    fire slots.  Ring loads 12 + 6 = 18 on every body (hring/nofrontrb.pkl).
  - hring/frontpow.py: which word can power which sticky with one RB on a separate body.  Each wmwmmm-class word
    powers 4 stickies (2-fold pairs), each mmmmww-class word 2, each ring word its own body's pair.  An RB on a
    separate body can't sit beside ring glue (it would stick), so the original RB cell is not available to it.
  - hring/frontsingle.py: 12 front bodies of 2 cells (RB beside the sticky's base side at its fire slot + 1 glue),
    words wmwmmm x4, mwmmmw x4, mmmwmw x2, wmmmwm x2: checker clean, ring load 18.  Exported (run_fs1.py, fronts
    prescribed, cap 4): **PASS 80/80 both orders at 18, fails at 17 (push limit)**.  Banked as
    **extension_bank/n4/n4_27**.  The front bodies carry and push nothing; they only pass an RB at one slot.
  - The ring cannot power itself with 12 cells: hring/rbshare.py removes all 12 RBs and lists every single RB or
    observer cell per body; each covers at most its own body's two pistons, so no cover with one block per body.
  - Two side-by-side rings sharing RBs (hring/tworb.py, 9 s, over the 5 s rule): at most 12 of the 48 pistons have
    the other ring's glue within distance 2 at the fire slot.  No cover.  Dead end.
  - Closing the front: slot level (tools/slot_closure.py --assign) the four words {wmwmmm, mmmwmw, mwmwmm, wmmmwm},
    which power all 12 stickies, close alone with **rider floor 5** (every piston a hopper).  {wmwmmm, mmmwmw,
    mwmmmw, mmwmwm} also 5, {wmwmmm, mmmwmw, mwmmmw, wmmmwm} 6.  So a 4-word front engine with bodies of <= 13 cells
    would close a PL18 flyer.  The front is empty, unlike the rear.
  - drive.py on the 2-cell front bodies (cap 18, --plen 4 --width 6): F_X0Qb drives itself (15 cells); the other 11
    then fail within 5 s.  One body at a time is not the way: the engine needs a dense interlocked cluster, the way
    the PL19 ring is one (each hopper touches 2-4 different bodies over its life).
- ~00:12 (12-10) Front engine, first geometry attempts (feng/).
  - Tower front (paper, checklist item): the rear hosts of a 3.333 screw all share one word, and each word powers one
    2-fold sticky pair, so a twin (2 screws) covers 4 of the 12 stickies; all 12 need three twins at phase shifts
    0, 1, 2, i.e. six screws.  One screw is 12 x 17 in cross-section, the twin 23 x 21 (fastflyer bounding boxes), and
    the ring's front face is 6 x 5, so the rear hosts can't all be within a 1-2 cell finger of it.  Mid-engine bodies
    need fingers of >= 4 cells through the rear layer: >= 19.  Not built.  The importer (tools/flyer_to_spacetime.py)
    also fails on the random mixed screw (a piston with no fire in the first cycle).
  - Segment plan (feng/fplan.py, covers from tools/carry_table.py): with each piston carried in 2-3 segments (one
    contact each), the best choice of push/pull per move and cover per piston gives **max riders 6** (32 segments);
    the free slot-level floor of 5 needs more contacts.  So a front body of <= 12 cells would make 18.
  - Router runs (tools/spacetime_route.py; feng1/feng2/feng3.py skeletons, froute2.py two-step candidates/route):
    - dense lane grids: carriers blocked (every side cell of a lane is another lane);
    - lanes 2 apart (quad2): carriers alone route at 21 cells, max load 17, but connecting the bodies does not finish
      in 5 s (flow model UNKNOWN; lazy cuts keep adding cells);
    - checkerboard (all four bodies beside every lane): side cells touch up to four lanes, frozen pistons get dragged;
    - region map (feng3.py: A top, B bottom, C left, D right, C|D line from A to B with the four triple lanes at its
      ends): carriers route (31 cells) but C and D take 9 riders at one slot, because lanes on the line sit side by
      side and every contact also carries its neighbour lane's piston.  Connected routes are first-feasible fills
      (~900 cells) that do not shrink within 5 s; greedy BFS joining (fconnect.py) leaves C and D in 9-12 pieces.
  - tools/spacetime_route.py: residual errors of kinds listed in `ignore` (other than no_carrier) are now allowed
    to remain (power is placed later); default behaviour unchanged.
  Lesson: the router can place carriers, but the bodies need a geometric template, as the PL19 ring had.  Next idea:
  each body as a perforated sheet at its own x, with every lane piercing all four sheets; a piston is carried by
  the sheet it is passing through, so the carry segments become relative x offsets between sheets.
- ~00:29 (12-10) **n4_28: ring cut to its rear half, load 14** (hring/frontstrip2.py, run_fs1.py; banked).
  - Every PL19 ring body loses all cells at x >= 2 (own sticky carrier K@+2, the predecessor's sticky pads, front RB):
    9-10 cells, rear RB and all 24 pistons kept.  Front bodies (prescribed) carry the 12 stickies at u2-u5 and power
    them; every addition is made with its 2-fold image, so only X0-X2 are worked on (~2 s).
  - Per sticky: try each 1-cell rot(wmwmmm) carrier (and none), then finish the missing slots with cells on helpers
    or new 1-3 cell bodies; keep the first choice that leaves nothing missing (the greedy one-shot version,
    frontstrip.py, blocked X0Pb at u5 with its own first cell and left 3-6 carriers open).
  - X2Qb / X5Qb at u5 has one free carrier only: the old ring cell X3 (3,5,2) / X0 (3,0,0).  On the ring it is cut
    off from its body (the sim moves only the connected part: tick 4 mismatch); as a 1-cell front body of word
    wmmwmm it works.  No other word fits there (all 4-move words tried).
  - Sim (tools/spacetime_trace.py, new): the first export failed because front bodies were not connected (lone RBs:
    the drive moves the port cell and what sticks to it); run_fs1.py now splits helpers into connected pieces
    (30 pieces, 30 cells).  Then 80/80 both orders at push limit 14; 13 fails (push limit exceeded).
  - Ring 14 < n4_26's 15 < n4_27's 18 < the closed PL19.  Next: also take n4_26's rear duties (pusher K ext, S1
    pusher pad) off the same ring, then the front engine.
- ~00:35 (12-10) **n4_29: both reliefs on one ring, load 10** (banked).
  - frontstrip2.py --base v1_s3.pkl (n4_26's design: rear helpers carry the pushers, ring 11 cells) applies the same
    front cut: ring bodies 7-8 cells, model clean in 2.5 s with the same kept cell (X3 (3,5,2) -> k_X3 / k_X0).
  - --noring: new helpers never take the ring's word class (only k_X0 / k_X3 have it); still clean.
  - Sim: 80/80 both orders at push limit 10 (9 fails, push limit).  The input cap had to go to 6: in before_natural
    order the rear helper h_X0Pa moves first and takes 6 blocks (after_natural: 4).
  - run_fs1.py now warns when a ring body is not one connected piece, and takes --cap for the input caps.
  Ring loads: closed PL19 -> n4_27 18 -> n4_28 14 -> n4_29 10.  Every duty but push victims, pull victims, the
  rear RB and the links is now on helpers.  Next: the rear RB (pusher power) on helpers too.
- ~00:42 (12-10) What a closing front must be (facts, no search).
  - Every 3.333 engine we have is of the tower class, and in every one the rest windows ww sit at slots of one
    parity: nk_lat_n4 (PL18, 12 bodies), screw6 (PL18, 6), openplus6 (PL18, 6), mixed_screw (PL15/16/17, 18-20
    bodies) all use only mmmmww, mmwwmm, wwmmmm (hoptrace words).  No closed engine of the wmwmmm class exists.
  - A tower body can power a sticky with an RB only at f = its first move after the window (w at f-1, m at f),
    so one engine powers f in {0,2,4} or {1,3,5}.  The ring's stickies fire at all six slots, so a tower front needs
    two engines one slot apart (each PL >= 15, plus the fingers that reach the stickies): no gain below 18 likely.
  - Pistons need carriers at 4 slots out of 6 with the frozen pair f, f+1 consecutive.  Only tower words rest at
    two consecutive slots, so only a tower body can carry a piston alone; a wmwmmm-class or ring body never can
    (that is why every ring piston has 2-3 carriers and why driving a helper always asks for new carriers).
  - drive.py on n4_29 pieces (cap 18): f_X2Pb's moves at slots 0 and 1 have no piston whose carriers close; the
    others fail the same way within 1 s.
- ~00:44 (12-10) Rear RB off the ring (frontstrip2.py --rbstrip [--rbkeep]): the helpers power every pusher except
  X0Pa, X1Pa, X2Qa (+ images), the ones each ring RB powers in its own body.  Every free cell beside those pushers at
  their fire slot touches ring glue, so a helper RB there is dragged (drags_moving / drags_static_source); observers
  likewise.  Dropping only X0/X3's RB is clean (load 9 on X0) but X1-type bodies keep 8 cells + 2 riders = 10.
  The 2 riders are the predecessor's pistons (the ring links), so 10 is where this family stops.
  Joining n4_29's 41 helper pieces into fewer bodies (hring/helpmerge.py, BFS glue paths per word and material):
  mmmwmw S joins 3 pieces into 11 cells (load 13), the rest find no clean path of <= 5 cells; merging buys little.
- ~01:01 (12-10) **A wmwmmm-class engine of all six phases** (screw6w/; first try at a non-tower 3.333 engine).
  - Slot level (tools/slot_closure.py): the six rotations R_k = rot(wmwmmm, k) close with **rider floor 4** (four
    words: 5); with the ring M0 M1 M2 added, still 4 everywhere.  screw6w/plan.py: screw-symmetric plans with
    2-segment covers reach 4; every plan needs carriers at ring distance 2 (R_k's sticky fired 4-k needs R_k+2 or
    R_k-2 at slot 3-k), so with S/H alternating, some carriers come from a body of the same material.
  - Template (screw6w/gen6w.py, ptp/gen2.py routing): lane P a push-then-pull run fired 3-k, lane Q a pusher fired
    1-k and a sticky fired 4-k, core column with RB at x0-1.  The Q sticky sits at +3 both before and at its fire
    slot (the body moves with it in slot 3-k), so no own RB can power it: an RB on the ring predecessor (which rests
    in that slot) does.  2-fold symmetry with a time shift: B_k = R_k+3 is A_k's rot180 image 3 slots later, and the
    body frames need an x shift of D_k[3] - 2 (sigma: x+2, t+3) for one consistent symmetry.
  - 2x3 grid layouts (p = 3, 4; lanes toward either row): skeletons are clean, every carrier need has candidates
    once the candidate box spans all lanes, and the carriers-only route closes (all errors gone) - but bodies are
    12-15 cells in 7-9 pieces with up to 7-9 riders (load 21-23 before any connection), and the connected route is
    infeasible at R = 2..4 (also lazy).  Same wall as the front engine: the router minimises cells, not riders, and
    cannot connect.  Not a path below 19 in this form.
  - ~01:05 Free core (CORE=rb: only contacts, pistons, RBs fixed) + the router's minload: carriers-only min load
    **15** (10 cells, 5 riders; cap 14 infeasible).  But each body is in ~10 pieces.  Flow connectivity: infeasible
    at R = 2, out of time at R = 3 (a 2-step run: carriers saved, then connect with 5 s).  Greedy symmetric BFS joins
    (screw6w/join6.py) climb 19 -> 23 -> 28 after three rounds with 7 pieces left and A1 unjoinable.  So the
    grid-skeleton screw is >= 19 once connected; a real design needs bodies that are compact by construction
    (as in the PL19 ring's tight links), not carrier cells scattered by a router.
- ~01:25 (12-10) **Six-phase wmwmmm screw: which layouts can exist at all** (screw6w/plan3.py, cover6.py, scan6.py).
  - PL19 tight 6-ring layouts (ptp/tightR_6.json, 250 distinct) with the screw words: 74 give a clean skeleton
    (free K2 RB beside P, predecessor power RB off every lane), but in every one the Q sticky has no carrier at
    f-1 (cover6.py: 1 s per layout, a carrier is only ever a cell beside the piston or behind it).  Its four sides
    are its own core, the predecessor's power RB and two lanes of neighbours; a core-side carrier touches the P
    sticky, which fires in that slot.  Tight links are too tight for this template.
  - plan3.py (covers of up to 4 segments, carriers restricted to ring offsets): the move at slot 5 (pull, fired 4,
    push impossible since R_0 moves at 4) has no cover without offset +-2.  Offsets {+-1}, {0, +-1}, {+-1, 3},
    {0, +-1, 3}, {0, +-2} never close; {0, +-1, +-2} closes at 4 riders (plan.py) and {0, +-2, 3} at 4 riders with
    3-segment covers (four stickies per body, fired 0, 2, 3, 4).  [Correction ~01:35: plan3.py first counted R_0's
    riders at s - k instead of s + k; fixed, the prism floor is **5** (octahedron still 4).]
  - Planar argument, one body per (y, z) column: the contact graph of {+-1, +-2} is the octahedron, of {+-2, 3} the
    triangular prism, and of {+-1, +-2, 3} K6 (not planar).  rho: R_k -> R_k+3 fixes no face of the octahedron, but
    the outer face of any symmetric drawing is fixed: no 2-fold symmetric 2D layout, rot180 or mirror.  The prism's
    fixed faces are its three quads, on which rho acts as a reflection, so a rot180 layout is impossible (the PL19
    symmetry); a mirror layout (reflect y, swap S/H, time +3) is possible.  So a rot180 screw needs bodies that share
    columns at different x (bridges behind or in front of the lanes) and pays cells for them.
  - Mirror prism plan, counted by hand: 4 sticky lanes + 4 power RBs + carriers for the mirror partner (4 stickies)
    and for R_k+-2 (3 stickies, one with 2 segments) ~ 16 cells + 4 riders ~ 20, before any ring duty.  With the
    router's carriers-only minimum 15 (~01:05) and every connected attempt >= 19, a wmwmmm-class front does not look
    like a way below 19.  Not built.
- ~01:35 (12-10) **Contact graphs decide the layout** (tools/contact_plans.py, new shared tool; screw6w/sheet1d.py).
  - contact_plans.py: exact single-cell carriers (a cell at a fixed x in its body's frame touches the piston at
    every slot start where their x agree, so a returning offset counts too; plan.py's segments turned out to agree),
    CP-SAT over push / pull and covers of <= 3-4 cells, prints the contact graph.  --forbid drops pairs.
  - 4-word front {A wmwmmm, B mmmwmw, C mwmwmm, D wmmmwm} (n4_27's power front): floor **5** with exact covers (the
    2-3 segment fplan.py said 6), and every optimum uses all six pairs (K4).  In a 2-fold layout (A<->B, C<->D) the
    outer triangle of a planar K4 would need a body mapped to itself: impossible, rot180 or mirror.  Without A-B the
    floor is **7** (K4 - AB: two triangles on C-D, rot180 possible with C-D through the centre); without C-D, or
    without both, no plan.  This is why every feng/ layout (grids, checkerboard, region map) jammed: the region map
    drew K4 with A-B through the C|D line.  A symmetric 2D front costs 7 riders, so PL18 needs <= 11 cells per body.
  - Six-phase screw: floor 4 (octahedron, plus offset 3 optional), prism (no offset 1) 5, no plan without offset 2.
  - Sheets (sheet1d.py): every body one yz sheet at its own x (all its carrier cells at one local x, lanes
    piercing every sheet) would make the planar argument void.  No screw-symmetric sheet stack exists for any
    push / pull template (offsets -6..6): each body has to carry at two or more x levels.
  - So the 2D-symmetric wmwmmm designs cost >= 7 riders (front) or need bridges through x (screw), on top of
    ~4 lane contacts, ~4 power cells and the carrier cells.  None of this points below 19; recorded as the result
    of the wmwmmm-class research item.
- ~01:39 (12-10) Local closure of the n4_29 helpers (contact_plans.py --only H, carriers = the bodies within 1 in
  (y, z) and 3 in x of H, lanes ignored).  23 of 25 helpers have plans (1-2 added riders on their neighbours);
  f_X0Qb and f_X3Qb (mmmwmw, neighbours X0 / X3 plus two helpers) have none: those two placements can never be
  driven from where they sit.  For the rest the contact level is not what blocks a drive; room for the helpers'
  own lanes is (as drive.py found at 21:13).
- ~01:48 (12-10) **Tower power front, checked in the model** (tfront/: engine.py segments a flyer into glue bodies,
  fit.py places the n4_27 ring behind mixed_screw_pl15).
  - New fact: a tower T_w powers f = w+2 with an RB and f = w+3 with an observer (slot_closure's unique-offset rule),
    so the even engine (T4, T0, T2) covers all six fire slots; the 00:12 paper count (one slot per word, six screws)
    missed observers.  mixed_screw's rear layer holds all three words (B10/B11 T4 at x 15-17, B28/B29 T0 and
    B14/B15 T2 at x 16-18), each body at load 13-15 (bodytrack), so +3 cells would still give PL18.
  - Both machines are rot180-symmetric in (y, z) with no time shift, so the ring's axis goes on the engine's:
    (dy, dz) = (3, 13); free are dx and the phase.  fit.py builds ring + engine bodies in the ring's slot frame,
    tries an RB or observer beside each sticky at its fire slot on a rear engine body with the right word, joined by
    up to 3 glue finger cells, keeps only checker-clean choices that stay off the engine's pistons (snapshots).
  - Result: closest clean offsets (dx 10-13) reach at most 6 of the 12 stickies (phase 4), and only with 3 finger
    cells (+4 cells on a load-15 body = 19).  The P stickies sit inside the ring's front face, 4-6 cells from any
    engine glue.  So this pairing does not give PL18; a front engine would need rear hosts shaped to the ring.
- ~01:52 (12-10) Correction to 01:25 / 01:35: **a mirror layout cannot have partner carriers either.**  The mirror axis
  lies between two columns and fixes every point on it.  A connected body with squares on both sides would share the
  two squares where it crosses with its own image.  So no body crosses the axis.  Across the axis, column (0, z) faces
  only its image (1, z).  The image of R_k's lane is R_k+3's lane, so R_k+3 can never touch R_k's lane.
  Consequences, with one body per (y, z) column:
  - the prism plans (they use offset-3 = partner carriers) have no mirror layout;
  - the six-phase screw has **no** 2-fold symmetric planar layout for any plan: every plan needs offset 2, so its
    graph contains the octahedron, the prism or K6;
  - the 4-word front's K4 - AB keeps its rot180 layout, and only that one.
  screw6w/README.md updated.
- ~01:53 (12-10) Two-level sheets (screw6w/sheet2.py): every body has its contact sheet plus one more x level.  There
  is no screw-symmetric stack for any template, offsets -6..6 (13 runs of 0.4 s).  So W-class bodies carry at >= 3
  x levels of their own frame.  They are thick in x, not sheets, and the shared columns of a symmetric design
  must interleave at several depths.
- ~02:00 (12-10) **First closed W-class engine: banked `bank/pl56/wmwmmm_screw6.flyer`, 80/80 at PL56, fails at 55.** (the first engine made only of W-class bodies: a bodytrack scan of the bank's 3.333 flyers at 02:16 finds W bodies only in ab_push_pull_9body PL71/PL85, mixed with tower and mmwmmw bodies; 15 large flyers gave no words)  It is a
  six-phase screw of all six wmwmmm rotations (24 pistons, 266 blocks, 2-fold symmetric).  Built from the
  carriers-only grid skeleton (load 15, 10 pieces per body) by glue joins over precomputed free cells
  (`screw6w/free6.py`, `joinfree.py`; join runs < 0.5 s; order A1, A2, A0).  The model load equals the sim PL.  Bodies
  are 50/36/33 cells.  Rerouting A0 from every root gives 50-52 again, so this skeleton costs ~40 join cells per
  body.  This is an existence result, not a record: W engines exist, and cheap ones need a compact skeleton
  (README: contact graphs).
- ~02:06 (12-10) Lowering it: no luck.  Each skeleton body's 10 cells need a Manhattan MST of 23-28 join cells (each
  W body touches four others across the 2x3 grid).  Warm-started CP-SAT (`improve6.py`) keeps 56.  Other grid
  skeletons join at 63-76.  A cube-face octahedron layout has no 2-fold symmetry: the x-axis pair is a sigma pair,
  and sigma keeps local x.  screw6w/README.md has the details.
- ~02:07 (12-10) Two tower engines in front of the n4_27 ring (one engine plus its rot180 image about the ring axis,
  each covering one sticky of every image pair), checked on paper with tfront/fit.py's geometry.  The ring's
  stickies span only y 0..5, z -1..3 (6 x 5, at x 3..6).  mixed_screw_pl15 spans 12 x 17 in (y, z), and its rear
  bodies (comps 0-5) span about 8 x 7.  So one engine centred on the ring already sits over the whole ring face, and
  two engines that do not overlap each reach only one edge of it.  This does not beat the single engine (6 of 12,
  load 19).  Not built.
- ~02:15-04:10 (12-10) Ring + tower front, second pass (tfront/scanpd.py, gap.py, fit.py SWAP=1).  The first contact
  between the n4_27 ring and mixed_screw_pl15 is always X0/X3 against the rear T4 bodies E0/E1, and it is a
  same-material glue contact.  Swapping the ring's slime and honey (still alternating) removes it, so the closest
  clean offset comes one block nearer in every phase: phi 0-1 dx 11, phi 2-3 dx 12, phi 4 dx 13, phi 5 dx 14
  (was 10-13).  Power coverage (an RB or observer on a rear engine body of the right word, at most 3 finger cells):
  phi 3 dx 12 and phi 4 dx 13 reach 4 and 6 of 12 stickies; the other phases reach 0-2.  X0Pb/X3Pb are never
  reached.  So coverage is capped by matching words to positions, not only by distance: each rear host powers one
  fire slot by RB (w+2) and one by observer (w+3), and only at its own (y, z).  The set cover with load budgets is
  moot.  **mixed_screw_pl15 cannot power the whole n4_27 ring; PL18 this way needs an engine whose rear hosts are
  laid out for the ring.**
  (02:21-04:10 paused at the user's request.)
- ~05:09 (12-10) **Spec for a tower front laid out for the ring** (tfront/towerpow.py, tools/slot_closure.py).
  - Every n4_27 sticky can be powered by a 2-cell tower body: an RB directly in front of the sticky's base (+x) and
    one glue cell beyond it, checker-clean, either material.  The words are forced or nearly forced:

    | sticky (image) | fire slot | RB host word | RB column (y, z) |
    |---|---|---|---|
    | X0Pb (X3Pb) | 1 | T5 only | (1, 1) / (4, 1) |
    | X1Pb (X4Pb) | 2 | T4 only | (3, 2) / (2, 0) |
    | X2Qb (X5Qb) | 0 | T0 only | (4, 2) / (1, 0) |
    | X0Qb (X3Qb) | 4 | T2 (or T3 observer) | (0, 2) / (5, 0) |
    | X1Qb (X4Qb) | 5 | T1 (or T2 observer) | (2, 3) / (3, -1) |
    | X2Pb (X5Pb) | 3 | T3 (or T4 observer) | (5, 3) / (0, -1) |

    So with RBs only, twelve tower bodies (each of T0..T5 twice, as rot180 images with **no** time shift, like the
    ring) each power exactly one sticky.  The 12 columns lie inside the ring's 6 x 5 face, at x 4..7.  Wherever two
    of them are adjacent (T4-T0, T0-T5, T5-T0, T0-T4) they must alternate slime / honey, and they can.
  - Slot level: the six towers close alone with rider floor 4, nearly all rigid (`slot_closure.py T0..T5 --assign`).
    {T0, T2, T4, T5} alone do not close (T0@4, T4@2, T5@2, T5@4).  With the ring words they do (floor 5), but only by
    pulling the ring with tower pistons, which is engine tow.
  - So a PL18 closure needs a 2-fold symmetric (no time shift) 12-body tower engine of all six words.  Each body
    needs its foot (RB + leg) in its column, and <= 14 cells at 4 riders.  The twin mixed_screw has all six rear
    words, but its symmetry has time shift 3, which the ring lacks (X0Pb fires at 1, its rot180 image X3Pb also at
    1).  So the twin cannot share the ring's axis.  This engine does not exist yet; it is the next design target.
- ~05:16 (12-10) First try at that engine's core, a six-tower screw (tscrew/README.md).  Its slot plan is rigid
  everywhere, with the prism as contact graph.  On a 2x3 grid at spacing 3, carriers alone route at load 19 in 8-9
  pieces per body, and free-cell joins leave bodies split at loads 68-82.  At spacing 2 the lanes collide.  Not a
  cheap engine; a compact hand layout would be needed.
- ~05:18 (12-10) Counting for the six-tower screw (tscrew/README.md): each body sits in 6 directed lanes, but a column
  has 4 sides, so lanes stack in x or bodies take two columns (`embed.py`: no one-lane-per-side grid embedding of the
  prism).  Estimate: 16 unstacked, ~21-25 with stacking and the ring foot.  The tower front does not reach PL18
  with this slot plan.
- ~05:22 (12-10) Twin engine + a time-shift-symmetric ring (paper check).
  - The twin mixed_screw has all six rear tower words.  Its symmetry is rot180 with a 3-slot time shift (E <-> O,
    T_w <-> T_w+3).
  - A ring with the same symmetry needs X_{i+3} = rot180(X_i) with lanes P and Q swapped.  250 of the 2000 tight
    6-rings in ptp/tightR_6.json have that property (e.g. index 7: bodies 0-2 as ring 0, bodies 3-5 with P/Q
    swapped).  Sticky pairs then need T_{f-2} and T_{f+1}, one even and one odd, so E and O would each serve one
    sticky of every pair.  Symmetry is consistent.
  - Geometry kills it.  In twin_screw_mmwmmw_tailplate the axis is (y, z) = (11, 12), on the E / O boundary.  Within
    +-3 of it, E's rear layer (x 15-18) has only B23 (mmmmww = T4); its T0 and T2 hosts (B59, B60, B29, B30) are 4-8
    away.  So each engine reaches about one word's 2-4 stickies, not 6.  The engines are 12 x 17 each and cannot
    move closer to the axis without touching.  Not built (the sigma-ring routing was not needed).
- ~05:26 (12-10) **Extension n4_30: n4_27 with tower-word power bodies, 80/80 both orders at 18, fails at 17.**
  hring/frontsingle_t.py caches every checker-clean (word, material, RB cell, glue cell) option per sticky (two
  runs < 5 s), then backtracks: fewest options first, keep a choice only if the design stays clean.  The greedy
  frontsingle.py --tower fails because the X1Pb and X2Qb power blocks interfere for the default glue directions.
  The result is 2-fold symmetric in position.  Words: X0Pb/X3Pb wmmmmw, X1Pb/X4Pb wwmmmm, X2Qb/X5Qb mmmmww,
  X0Qb/X3Qb mmwwmm, X1Qb/X4Qb mmmwwm, X2Pb/X5Pb mwwmmm.  That each tower word powers one sticky pair was already
  in hring/frontpow.py (12-09 21:55); tfront/towerpow.py re-derived it.  Banked via plates/publish.py; contracts
  re-verified with tools/extension_contract.py --samples.

- ~05:35 (12-10) mixed_screw_pl15's structure (`hoptrace`): 20 glue bodies of three even words (mmmmww, mmwwmm,
  wwmmmm; 6-11 cells), and pistons that change carrier and fire pattern from cycle to cycle (e.g. piston 0 rides A
  three cycles, then C).  So it is not slot-periodic, and the slot model cannot describe it: at slot level the even
  towers alone do not close (T0@4, T2@0, T4@2 need pulls fired at odd slots with no carrier;
  `slot_closure.py T0 T2 T4`).  No six-word variant of it is evident.
- ~05:45 (12-10) **Ring at 17 that keeps both RBs (s1t/).**  The worst-slot riders of X_{i+1} always include both
  lanes of X_i.  So removing one pad cell that carries X_i's two stickies (or pushers) in those slots drops X_{i+1} to
  12 cells + 5 riders = 17 (`s1t/base.py`, `s1t/shed1.py` lists every such cell).  1-cell tower bodies of words T0
  and T2 can take over every shed duty (`s1t/carry1.py`, `s1t/combo.py`: clean model design, ring 16/17).  But:
  - the front sticky pads (S1 at x = 1, S2 at x = 2) are the only glue link to K@+2 and the front RB in X1, X2, X4 and
    X5 (the run_fs1 export warns that the bodies split; `shed1.py` marks them SPLITS);
  - X2Qb / X5Qb cannot be carried from outside at u2 or u5 (every cell beside them touches X1Pb in its fire slot or
    same-material ring glue), so X0 / X3 cannot shed a front pad either.
  So every connected shed is at the rear (S1 pusher pad, K ext; as in n4_26).  Rear tower helpers would put tower
  bodies in the back, so this was not pursued.
- ~05:50 (12-10) **Extension n4_31: n4_27 powered by four tower words, 8 front bodies; 80/80 both orders at 18,
  fails at 17** (pow4/).  Even towers can power most stickies, some through observers: X1Pb T0 RB, X1Qb T2 obs,
  X2Pb T0 obs, X2Qb T4 RB, X0Qb T2 RB (`tfront/pow2.py`, 2-cell bodies with the glue on any side).  Only X0Pb needs an
  odd word (T5, or W-class wmmmwm / wmwmmm, or M0).  pick4.py puts same-word, same-material power cells in one body
  (8 bodies: T0, T2, T4, T5 as slime / honey images) and backtracks; enum4.py lists the picks, and the one with X1Pb's
  RB forward at (5, 3, 2) lets tools/spacetime_join.py join the T0 pieces (15 cells).  Slot level: {T0, T2, T4, T5}
  does not close; adding mwmwmm closes it with rider floor 5; the ring's spare (only in its 16-load slots) does not
  replace mwmwmm.  So the engine target is 10 bodies (n4_30 needed 12, of six words).
- ~05:57 (12-10) Engine for n4_31, paper only (tscrew/README.md).  With T1 / T3 pairs added every piston is rigid.
  If each copy-S victim takes its hosts from copy H and vice versa, the contact graph is the bipartite double cover
  of the prism (the hexagonal prism), and every lane joins slime to honey, so the single screw's same-material
  problem disappears.  But each body still sits in 6 lanes with 4 side columns (one more in line with its own
  column), so one lane per body stacks in x: ~20 per body before the ring feet.  The hexagonal prism's outer hexagon
  must enclose the inner one, which at lane spacing 2 needs long plate bodies.  Not built.
- ~06:00 (12-10) Two more power ideas for n4_27's ring, both negative.
  - **Hard power through ring glue** (`tfront/powhard.py`): an observer facing a ring glue cell that touches the
    sticky.  Each sticky touches exactly one ring glue cell at its fire slot (the successor's S2 pad), and no
    observer of any of the 15 words fits there cleanly.
  - **Pushed passengers (paper).**  A front block directly in front (+x) of a moving ring cell is pushed along, with
    no piston of its own, and its cells count in that push.  Ring bodies have 2 spare blocks only in their two light
    slots (16 there, 18 in the others): 6 bodies x 2 slots x 2 = 24 block-pushes per cycle.  A power block moves 4
    times per cycle, so 12 blocks need 48.  6 blocks (one per ring body, powering both of its stickies) would fit
    exactly, but no single block can do it: an RB needs the ring body's own word (then it stays in front of that
    body in its heavy slots too: 19), and an observer has one output direction, while X0Pb and X0Qb are on different
    sides of it at their fire slots.
- ~06:05 (12-10) Ring-driven front, first look (rdrive/).  Slot level: n4_28's six helper words (mmmwmw, mwmwmm,
  wmmmwm, mmwmwm, mwmmmw, wmmwmm) close with only the ring (M0-M2) as hopper carriers and no tower engine, adding at
  most 3 riders per body (ring 14 + 3 = 17).  But n4_28's helpers are 30 scattered pieces: merged by word and
  material (`rdrive/merge.py`) and joined over free cells, the mmmwmw helper becomes 29-31 cells and three other
  words do not connect at all.  So a ring-driven front needs helpers placed for the drive from the start (few
  compact bodies), not n4_28's placement.  Not continued.
- ~06:15 (12-10) **How mixed_screw_pl15 closes with even towers only** (hoptrace, 4 cycles).  Almost all of its
  ~50 pistons are pushers (P+x; 4 stickies).  Many are powered for a window of 2-4 slots (by RBs on bodies whose
  offset to the piston stays put for a while) and fire in whichever slot of the window the push can go through; a
  blocked push leaves the piston angry and it retries later.  So a piston's fire slot changes from cycle to cycle
  (piston 10: powered at 4, 5, carried on; fires at 0 next cycle; then at 1), and a piston is carried by different
  bodies in different cycles.  The slot model (`tools/spacetime.py`, `tools/slot_closure.py`: one fire slot per
  piston, powered exactly then, one carrier plan per cycle) excludes this, which is why it says the even towers do
  not close.  A front engine for n4_31 in this self-timed regime might need no T1 / T3 / mwmwmm bodies; designing one
  needs a model with power windows and retries (or a hill climb, which is a search).
  Consequence for the ring's power (idea, not tested): a sticky may be powered for a window [f-1, f] if its
  extension is blocked at f-1 (head cell occupied at that slot start), so it fires at f.  Then X0Pb (f = 1) could take
  power from an even tower whose RB touches it at slot starts 0 and 1, and n4_31's T5 bodies could go.  It needs a
  blocker in the head cell at slot 0 that leaves during slot 0, and the window must end at f (power at f+1 would
  stop the pull).
- ~06:16 (12-10) **Front engine for n4_27 with the ring's spare as a carrier** (rdrive/pwsat.py; tools/contact_plans.py
  gains `--cap NAME=K@slots`).  The n4_27 ring bodies load 16 in two of their moving slots (X0/X3 at 1, 4; X1/X4 at
  2, 5; X2/X5 at 0, 3), so each could carry 2 more pistons there.
  - Slot level (pwsat.py: CP-SAT picks front words that power all 12 stickies and drive themselves): the smallest set
    is still {wmwmmm, mmmwmw, mwmwmm, wmmmwm}; with the ring's spare the rider floor drops from 5 to 4 (the ring
    carries 2 pistons in each of its light slots); without it, {mmwmwm, mwmmmw, mwmwmm, wmmmwm} also closes at 5.
  - Exact single-cell carriers (contact_plans.py ... M0 M1 M2 --only A,B,C,D --cap M0=2@1.4,M1=2@2.5,M2=2@0.3): no
    plan uses a ring cell; floors and graphs are unchanged (K4 at 5, K4 - AB at 7, C4 at 6, none without C-D).  A
    ring cell at a fixed x meets a T_f piston in slots that are never only its light slots.  So the ring's spare does
    not help the W front.
  - Correction to the 01:35 layout argument: it holds for a 4-body front mapped to itself with a 3-slot time shift
    (A <-> B, C <-> D).  The ring's own symmetry has no time shift (X_i <-> X_i+3, same word), and n4_27's power front
    may be two separate 4-body clusters, one per half ring (X0-X2 stickies, then the image for X3-X5): each word in
    a cluster powers the stickies it can (X0Pb A/D, X0Qb A/B/C, X1Pb C/D, X1Qb B/C/D, X2Pb A/C, X2Qb B).  A cluster
    needs no symmetry of its own, and a planar K4 (triangle with a centre body) is fine.  What still blocks it is the
    cell count: at 5 riders a front body may have 13 cells, and it needs ~3 lane contacts, ~4 carrier cells, ~4 power
    cells for the 16 engine pistons, 1-2 ring power cells, plus the joins (the W screw's bodies are 33-50 cells,
    feng/'s routes never connected).  Not built.
- ~06:29 (12-10) **Extension n4_32: the PL19 ring keeps both RBs at load 18; the front only carries 12 single-slot
  sticky moves, 6 cells of two words** (s1t/relink.py, relbase.py, relhelp.py; banked, 80/80 both orders, fails at
  17 with push limit exceeded at tick 2).
  - The 05:45 result said front pad sheds split the ring body.  relink.py adds one glue cell after the shed: for
    X1, X2 (and images) every front pad shed relinks with one cell, and X0 / X3 relink after shedding their own
    sticky carrier (2,0,1) with (1,0,0).  Each body stays at 13 cells with worst 5 riders.  X0 / X3's S1 / S2 sheds
    (2,0,0), (3,0,0) do not (none / X5Qb at u5).
  - Open duties (relbase_a): X0Pb at slots 3, 4, X1Pb at 4, X0Qb at 0, 1, X1Qb at 1 and images: u2 / u3 only.
    carry1.py --pkl: one mwmmmw slime cell at (1,2,1) carries X0Pb u2-u3 and X4Pb u2, its honey image (1,3,1)
    X3Pb u2-u3 and X1Pb u2; mmwmwm cells (1,-1,2) and (1,1,3) carry X0Qb u2-u3 and X1Qb u2 (T0 / T1 / wmwmmm and
    T2-T4 / mmmwmw fit the same places).
  - Closing it: the helpers need driving.  With ring caps (contact_plans --cap: X0 class 2 spare at slots 1, 4,
    X1 / X2 classes 1 spare) no {P, Q} pair has a plan, and with two extra words the best is K4 at 5 riders, never
    using the ring: the same 4-word W front as n4_27.  mixed_screw_pl15 as a carrier front (tfront/fit_rel.py, the
    relinked ring at the closest clean offsets, glue + <= 4 fingers on any engine body of the right word): the Pb
    duties are never reached, the Qb duties only at phi 2 dx 12 with 4 fingers.  (These fit_rel runs took 6.6-7.9 s,
    over the 5 s cap; not repeated.)
- ~06:33 (12-10) Sheets for the 4-word W cluster (screw6w/sheet4.py: each body one yz sheet at local x = 0, lanes
  pierce all sheets, holes allowed, no symmetry): no offsets in -6..6 give every move a cover.  mwmwmm's move at
  slot 2 (pull fired 1 or push fired 2) never meets a sheet at its level in all its moving slots.  The same holds
  for {mwmmmw, mmwmwm, mmmwmw, wmwmmm} (n4_32's words).  With towers as n4_32's carriers (T0 / T1 for Pb,
  T2-T4 for Qb) the best 4-word sets have floor 6-8 (exact single-cell carriers), worse than the W set.
- ~06:35 (12-10) **n4_32 cannot be closed as built: the X0Pb / X3Pb carrier is enclosed** (s1t/encl.py: BFS over
  cells where a slime cell of the word and its honey image add no checker error).  Every carrier of X0Pb at slot 4
  sits at (1,2,1) or (2,2,1) (mwmmmw, mmmwmw, mmwmwm, mwmwmm, wmwmmm, T0, T1 all tried) and reaches at most one
  more free cell.  X0 / X3's other sheds do not relink, and relink choice b leaves X2Qb at slot 3 with no carrier.
  Tower carriers fit the duties in the model (T0 for Pb, T2 for Qb: relhelp_t.py, clean), with the same enclosure.
  The Qb carriers are open to the front: 2-3 cells to x >= 3, then one per x step.
- ~06:37 (12-10) n4_27's X0Pb power options are open to the front (tfront/powopen.py: glue cell + BFS over free cells reaches x >= 6 for wmmmmw, wmmmwm, wmwmmm), unlike n4_32's carriers.  HANDOFF prompt updated.
- ~06:39 (12-10) The 4-body W cluster joined the screw's way (feng/r0_quad2.pkl: carriers routed, 8-9 single cells per
  body, load 17 unconnected; tools/spacetime_join.py free + join in 4 orders, < 0.5 s each; feng/pow_join.py adds
  power with hring/drive.fix_power): connected at 30-53 cells per body, load 54-57 before power, and 4-5 of the 16
  pistons then have no power option (plen 3).  So spread-out carriers cost ~25-40 join cells per body here too, as
  in the PL56 screw: a W front at 18 needs a compact template, not joins over a lane grid.
- ~06:40 (12-10) Why n4_32's carrier is enclosed, and why every relink variant has the same problem: the Pb stickies
  face the ring's centre (the 2-fold axis, y 2.5, z 1), and their u2-u3 carriers sit at (1..2, 2..3, 1), inside the
  ring.  Every shed cell in shed1.py's list carries a P and a Q piston together (both stickies of one body, or both
  pushers), so every shed leaves a Pb duty in that pocket.  Only the Qb carriers are open to the front.
- ~06:49 (12-10) **Extension n4_33: the 12-ring version of n4_32, with even-tower carriers that are open to the
  front** (s1t/relink_env.py, relbase12.py, sym12.py; banked, 80/80 both orders at 18, fails at 17).
  - Every 12-ring body has front relinks (relink_env.py on ptp/pl19_t12.pkl); relbase12.py uses one pattern per
    class (class 0 its own sticky carrier, classes 1 / 2 the S1 sticky pad), rot90 symmetric: 13 cells, worst 5
    riders, 24 open single-slot sticky carries.
  - sym12.py places a 1-cell body with its three rot90 images ((x,y,z) -> (x,z-5,6-y), slime <-> honey) per orbit:
    mmwwmm at (1,0,3) and (1,2,4) (Qb), wwmmmm at (2,2,1) and (2,4,2) (Pb), 16 cells, only even tower words.  (A
    non-symmetric greedy pass, greedy12.py, found W words or mmmmww as well.)
  - Unlike the 6-ring, the 12-ring's Pb carriers are not enclosed: from every carrier cell a straight glue path
    reaches x = 9 (encl_env.py, BFS 8-9 steps).
  - Closing it needs an even-tower engine whose T0 / T2 bodies reach these 16 cells.  mixed_screw_pl15 does not as
    placed (tfront/gap_rel.py: nearest right-word engine glue 3-8 cells away at the closest clean offset; ring and
    engine centres differ by a half block in z, so no common rot180 axis).  Even towers do not close at slot level
    (contact_plans: no plan for T0 T2 (+T4, +T1/T3/T5, +mwmwmm), with or without the ring's spare): only a self-timed
    engine like mixed_screw can be the front.
- ~06:52 (12-10) How mixed_screw_pl15 makes the even-tower moves the slot model cannot (T0@4, T2@0, T4@2; hoptrace
  48 24 12).  Example: piston 121 pushes E (wwmmmm).  Cycle 1: powered at slots 2, 3, 4, it rides E at 2 and 3
  (E is pushed by other pistons then, so 121 is moving and skipped) and fires on E at 4, a push right after a move.
  Cycle 2: powered at 2 only, it fires on E at 2 itself.  So every body has a pool of pushers powered over windows.
  Whichever one is free acts first, and the others ride the victim and act later.  The slot model's race rule
  (no push right after a move) and its fixed fire slot exclude exactly this.  slot_closure --norace alone does not
  help: T0@4 still has no power source with a unique offset.  A slot model with pusher pools would need power
  windows plus a "victim moving -> skip" rule.  Not built.
- ~06:53 (12-10) The 12-ring's stickies can all be powered by even towers (tfront/pow2_env.py, RING=ptp/pl19_t12.pkl,
  tower words only, 2-cell bodies): X0Pb T4 observer (or T5 RB), X0Qb T2 RB, X1Pb T0 RB, X1Qb T2 observer, X2Pb T0
  observer, X2Qb T4 RB (rot90 images the same).  On the 6-ring X0Pb needed T5.  So both 12-ring interfaces (front
  power as n4_27, front carriers as n4_33) use even towers only.  The power version was not built.
- ~06:54 (12-10) What a pusher-pool slot model would need (from the 06:52 trace, for the next session):
  - pool members ride their own victim V (V's glue carries them), so when another member pushes V first in a tick,
    the rest are moved with V and skipped that tick (moving pistons do not act);
  - the race rule's case "the carrier at f-1 does not rest at f" is harmless when that carrier is the victim and its
    move at f is this push (121 rides E at 3 and pushes E at 4);
  - power may be on over a window, as long as in every slot where V should rest no member is powered and free, and in
    every slot where V should move at least one is (the schedule then changes from cycle to cycle, as in mixed_screw).
  The current slot_closure / contact_plans models (fixed fire slot, unique-offset power, race rule) are the
  deterministic special case.  Even towers close only in the pool model, so any even-tower front for n4_33 has to be
  designed in it.
- ~06:56 (12-10) The small PL18 3.333 engines in hill_climb_3p333 (screw6_pl18, 5x10x11; openplus6_pl18, towerless
  6x8x10) and openplus3_pl19 are all odd-tower engines: flyer_graph gives words mwwmmm / wmmmmw / mmmwwm only
  (rotations of mmmmww).  So they are complete mmmmww engines: as a back they break the 12-09 ruling, and as a front
  they are odd towers, which n4_33's carriers (T0 wwmmmm, T2 mmwwmm) do not take.  Their bodies carry 10-12 cells,
  so there is no spare load for ring pistons either.
- ~07:04 (12-10) **n4_34**: n4_33 with odd tower carriers.  carry1.py --pkl relbase12.pkl --words T1,T3,T5 finds
  carriers for every open duty, and sym12.py --words mwwmmm,mmmwwm,wmmmmw closes all 24 with 16 one-cell bodies:
  mmmwwm S (1,0,3), mmmwwm S (1,2,4), mwwmmm S (2,2,1), mwwmmm H (2,4,2), each with its three rot90 images (0.4 s).
  run_fs1.py 18: PASS 80/80 both orders (38.8 s / 31.3 s); at 17 both orders fail (push limit exceeded at tick 2).
  Banked as extension_bank/n4/n4_34.  Odd towers are the words of the compact PL18 engines (screw6, openplus6).
  Slot level: T1 T3 T5 alone leave T1@5, T3@1, T5@3 open (slot_closure); contact_plans finds no plan for T1 T3 T5 plus
  any one word (T0 T2 T4, M0-M2, the six W words).  With two more words, floor 5 for {T0, mmwmwm}, {T2, wmmmwm},
  {T4, wmwmmm} (the same set rotated by 2 slots) and for {M_i, W word} (M0+mmwmwm, M1+wmwmmm, M2+wmmmwm); floor 6 for
  two W words.  The contact graph is K5 minus one edge.  The M word must be a front body: with the ring's spare in
  its place (--cap M0=K@..., K <= 2) there is no plan.  One body per word and material would need 4 fingers over an
  8 x 10 patch of the ring face (about 20 glue cells), so the front has to be many light bodies.
- ~07:06 (12-10) **Correction to 06:56 and 07:04: tower parity is relative to the engine's start phase.**  hoptrace on
  openplus6_pl18 with W0 = 24 reads its words as mmmmww / mmwwmm / wwmmmm (even); flyer_graph from tick 0 reads
  mwwmmm / wmmmmw / mmmwwm (odd).  Starting an engine one slot (2 ticks) later turns every word into the other parity,
  and the joined flyer may start the engine at any phase.  So "odd" and "even" engines are the same engines, and
  n4_33 (T0 / T2 carriers) and n4_34 (T1 / T3 carriers) are two phase choices of one interface, at different cells.
  What stays true: one engine's bodies all have one parity (relative to each other), so for a fixed phase it gives
  either n4_33's or n4_34's words.  The closure facts are the same up to rotation: towers of one parity close with two
  more words (floor 5: for T1 T3 T5 these are T0 + mmwmwm, T2 + wmmmwm, T4 + wmwmmm, or a front M_i + a W word; for
  T0 T2 T4 the same rotated by one slot).  The 06:56 sentence "odd towers, which n4_33's carriers do not take" is
  wrong: screw6 / openplus6 run one slot shifted are even.  Their bodies still have no spare load.
- ~07:09 (12-10) **Can the 12-ring carry its own 24 open duties?** (s1t/ringself12.py, ONLY= per duty pair, each run
  < 2 s.)  Capacity fits exactly: relbase12's loads per slot are X0 16/18/16/18 (slots 1 2 4 5), X1 18/17/18/17
  (0 2 3 5), X2 17/18/17/18 (0 1 3 4), so the spare is 2 at slots 1, 4 (class 0) and 1 at 0, 3 (class 2), and per
  three ring bodies the duties need 1, 2, 1, 2 carries at slots 0, 1, 3, 4.  Geometry also fits: every duty has 9-14
  ring cells that carry it with no checker error (any class, own body or a neighbour).  But every such cell plus the
  best drop of one glue cell from the same body still gives load 19.  Reason: a duty slot is the first slot of the
  carrier's two-slot run (X0 moves 1-2, 4-5; X2 0-1, 3-4).  Carrier and sticky move together in that slot, so they
  still touch at the start of the next one, where the carrier moves again and the sticky is charged to it: its
  heavy slot reaches 6 riders.  So no mmwmmw body at the ring's load can carry these duties.  The same holds for a
  second copy of the ring in front.  Single-slot carriers at a run start need a body that rests in the next slot
  (a T or W word) or one light enough to take the extra rider.
- ~07:11 (12-10) Where n4_34's 16 carrier cells sit (y-z map of s12odd.pkl, ring cells #):
  ```
   10  .  .  .  . 1s  #  #  #  #  .  .  .
    9  .  . 1h  #  #  #  #  #  # 1s  .  .
    8  .  #  #  #  #  . 3s  .  #  #  .  .
    7  .  #  #  . 3s  .  . 3h  #  # 1h  .
    6  .  #  # 3h  .  .  .  .  .  #  #  .
    5  .  #  #  .  .  .  .  . 3h  #  #  .
    4  . 1h  #  # 3h  .  . 3s  .  #  #  .
    3  .  .  #  #  . 3s  .  #  #  #  #  .
    2  .  . 1s  #  #  #  #  #  # 1h  .  .
    1  .  .  .  #  #  #  # 1s  .  .  .  .
      -5 -4 -3 -2 -1  0  1  2  3  4  5  6   (y; rows z; 3 = mmmwwm at x 1, 1 = mwwmmm at x 2; s / h material)
  ```
  The eight T3 cells are inside the ring's hollow (about 6 x 6), and the eight T1 cells sit outside its four corners.
  Each word and material has 4 cells in a rot180 quadruple.  Joined into one body, with straight stalks to x = 5 and
  a frame there, that is about 25 cells, so the front must be many small bodies: at least an inner group in the
  hollow and four corner groups outside.
- ~07:13 (12-10) Idea, not built: **a pusher-pool ring (push-push without a third-party RB).**  FLOOR section 4
  drops push-push because the second pusher B sits at the same offset (-1) at the starts of c+1 and c+2, so the
  owner's RB powers it a slot early.  In a pool that is the point.  Let both pushers A, B of body X (class c)
  ride X and be powered by X's own RB at both starts (a window [c+1, c+2]).  At c+1 one of them fires (random
  order); the other cannot push the now immovable X, X's glue carries it +1, and it fires at c+2.  X moves at
  c+1 and c+2 in either order, with no sticky and no third-party RB.  What it costs:
  - roles swap at random from cycle to cycle.  The first pusher ends c+2 at -3 and must be carried in all of
    c+3, c+4, c+5, c (4 moves against X's 2); the second ends at -2, is frozen through c+3 and needs c+4, c+5, c.
    So the carriers of each pusher must work for both roles: touch it at c+3 in role 1 (at -3) but not in role 2
    (at -2, extended).  This is a one-block offset, so it is possible in principle;
  - the run c+4, c+5 needs a second pool (A', B'): after the first run neither pusher is back at -1 by c+4;
  - two contacts per pool (A and B cannot share one cell's -1), so 4 contacts per body.  FLOOR's lane estimate for
    push-push (>= 15 cells) assumed fixed fire slots; with pools A' and B' could share A's and B's lanes at other
    offsets.  Not worked out;
  - the models do not cover it: slot_closure / contact_plans have fixed fire slots and the race rule, spacetime.py
    one carrier plan per cycle.  NOTES 06:54 lists what a pool model needs.
  If a pool body fits in 13 cells with <= 5 riders, this is a single-ring PL18 with no front, which no current
  argument excludes.
- ~07:19 (12-10) Pusher-pool ring, worked on paper (follows 07:13).  Sim check of the core step (SIMULATION.md):
  power is cached per tick from the start arrangement, and a candidate piston is re-checked before its update.
  When A pushes X first, X's glue (also the contact directly in front of B) drags the retracted B (state 0 is
  movable), B is skipped that tick, receives no power while moving, and fires at the next slot start.  Either order
  gives X two moves.  So the pool step is legal in the simulator.
  A cheap body template (X frame at the start of X's rest slot c; pool 1 fires at c+1 / c+2, pool 2 at c+4 / c+5):
  - glue centre (0,0,0), four contacts (0,+-1,0), (0,0,+-1), RB (-1,0,0) powering all four pushers when they sit at
    x = -1 (only at the starts of their two fire slots); pool 1 in lanes +-y, pool 2 in lanes +-z;
  - the contacts themselves carry the pool partner at x = -1 (adhesion to the block behind them);
  - pushers sit at x = -2 while X moves in the other pool's run, so X needs glue beside the lanes at x = -2: two
    corner columns (0,1,-1), (-1,1,-1), (-2,1,-1) and (0,-1,1), (-1,-1,1), (-2,-1,1), each beside one pool-1 and one
    pool-2 lane;
  - 12 cells.  Own riders 3 / 2 / 3 / 2 (c+1, c+2, c+4, c+5).
  - In X's rest slots the pushers must gain on X: at c both pool-1 pushers from -2 and pool 2's first pusher from -3;
    at c+3 the reverse.  One foreign glue cell at (-2, 1, 1) serves the +y lane at c and the +z lane at c+3, and
    (-3, 1, 1) serves the first pushers; the same at (-2..-3, -1, -1).  Tracing every slot: the provider must be of
    class c+1 (a class c+2 cell drags the firing pushers at c+1), and it may have no cell at x = -1 in that column
    (at c+2 it would drag the second pusher as it fires); cells at -4 are harmless.
  - Riders with foreign carries: X serves two class c-1 bodies in their rest slots (X's c+2, c+5), 3 carries each
    split over two providers, so X's worst slot is 2 + 4 = 6 (12 + 6 = 18), average 2 + 3.
  - Obstruction: the foreign cells are not free.  A provider's corner column reaches up to its contacts at x = 0,
    so used as X's foreign corner it must sit at r = -2 (cells at -2, -3, -4).  Around any serve cycle (classes
    c -> c+1 -> c+2 -> c) the slot-0 x offsets then sum to (-2) + (-2) + (-1) = -5, not 0, so no finite
    arrangement closes.  Separate foreign cells cost 4 per body: 16 cells + 5-6 riders, worse than 19.
  So this template does not beat PL19.  A pool body would need provider cells that sit two or three blocks below
  the provider's core with no glue above them in that column (about -7 summed over the three classes).
- ~10:13 (12-10) The 12-ring cannot power itself with one RB per body either (hring/rbshare.py ../ptp/pl19_t12.pkl,
  2.0 s): with all 12 RBs removed, every single-RB option of every body powers at most its own two pistons (P + Q at
  the same fire slot), so 24 RBs are needed, as built.  With observers (--obs) the run took over 5 s and was stopped;
  not repeated.
- ~10:14 (12-10) Addendum to the 07:19 offset obstruction (pool ring).  Let s be the provider-frame x of the provider
  cell that lands at X's -2 (the K-column top gives s = 0), so r = -2 - s.
  - Serve cycles through successors (X(c) <- c+1 <- c+2 <- c): sum of r = +1, so the sum of s is -7.
  - A class c+2 provider (predecessor) drags the first pusher as it fires at c+1.  Under pool rules that is only a
    role swap if it touches one pool-1 lane: the dragged pusher stays at -1 and fires at c+2.  Cycles through
    predecessors then need sum of r = -2 (sum of s = -4).  A mixed 2-cycle (X <- S, then S <- a class c body acting
    as S's predecessor) needs r_a + r_b = -1 (s_a + s_b = -3).
  - In every case some provider cell sits at frame x <= -1 with no glue of the provider directly above it in that
    column (above it would be X's -1, which drags the second pusher at c+2).  Reaching such a cell sideways costs
    about 2 extra cells per corner (e.g. (-1,2,-1), (0,2,-1), (0,2,0) instead of (0,1,-1)), so the template stays at
    about 16 cells.
- ~10:15 (12-10) Evidence re-run for the final report:
  - bank/pl19/push_pull_mmwmmw_tight6.flyer: scripts/bank_add.py --dry-run --limit 19 passes (bank standard 80/80;
    distance 3333 in 10000 ticks, 20000 extensions, 0 failures, 106 blocks); tight12 the same (40000 extensions,
    212 blocks).  Both with the file push limit patched to 18: "80 sample(s) failed".
  - bank/pl56/wmwmmm_screw6.flyer at 56: passes (20000 extensions, 0 failures).
  - n4_32 / n4_33 / n4_34 rebuilt from their pickles (hring/run_fs1.py 18 --samples): PASS 80/80 in both orders each
    (25.0 / 18.4 s, 27.3 / 30.4 s, 38.9 / 34.8 s).
- ~10:16 (12-10) **Pool step checked in the simulator** (pooltest.py: slime plus with an RB behind its centre, two
  free pushers in the +y / -y lanes at x = -1, one tick per fastflyer-sim run; under 2 s for 2-4 seeds).  Seed 0:
  the -y pusher fires at tick 1 (state 1, now at x -2 from X), the +y pusher is dragged along (still at -1, state 0),
  and at tick 3 (the next slot start) it fires and X moves again.  Seeds 1-5: the same with the roles swapped.  So
  X moves at two consecutive slots whichever pusher goes first, powered only by its own RB, as 07:19 assumed.
- ~10:20 (12-10) **Extension n4_35: the 12-ring without its 12 front RBs (12 + 6 = 18), its 24 stickies powered by
  three even tower words only** (tfront/pow12sym.py, 2.7 s: first clean rot90-symmetric 2-cell option per sticky of
  X0-X2).  X0Pb T4 observer, X0Qb T2 RB, X1Pb T0 RB, X1Qb T2 observer, X2Pb T0 observer, X2Qb T4 RB, each x4.
  run_fs1.py 18: PASS 80/80 both orders (44.1 s / 41.2 s); 17: both orders fail (push limit exceeded at tick 2).
  On the 6-ring X0Pb needed T5 (n4_30 / n4_31); on the 12-ring T0, T2, T4 suffice, which is mixed_screw_pl15's word
  set.  But mixed_screw's rot180 centre and the ring's differ by half a block in z (NOTES 06:4x), so a joint
  placement is not symmetric.
- ~10:22 (12-10) n4_35's power bodies are all open to the front (tfront/open12.py: BFS over cells where one more glue
  cell of the body, with its three rot90 images, adds no checker error; each run < 1 s): from the glue cell to
  x >= 9 takes 6 / 4 / 3 / 5 / 4 / 5 steps for the X0Pb / X0Qb / X1Pb / X1Qb / X2Pb / X2Qb bodies.  So a T0 / T2 / T4
  front engine could reach every power cell of the 12-ring with 3-6 finger cells per body, unlike the 6-ring's
  enclosed X0Pb carrier in n4_32.
- ~10:24 (12-10) Two small facts for n4_35's front:
  - Symmetry centres: a rot90 ring's centre has both (y, z) coordinates integer or both half-integer (the 12-ring:
    (0.5, 5.5)); mixed_screw_pl15's rot180 centre is (5.5, 14), one half and one integer, and swapping or mirroring
    axes keeps that mismatch.  So no rot90 ring shares a symmetry centre with mixed_screw; only 2-fold rings can
    (the 6-ring, (2.5, 1), as tfront/fit.py used), and there X0Pb needs a T5 power body.
  - Slot level (tools/contact_plans.py --only T0,T2,T4, the towers' moves planned, everything else a carrier):
    with the ring words M0-M2 as carriers the towers close at rider floor 2, but with the ring's real spare
    (--cap M0=2@1.4,M1=2@2.5,M2=2@0.3, n4_27 / n4_35 ring light slots) there is no plan.  So the tower front needs
    its own carriers (front M bodies would be a second ring) or pools.  slot_closure: T0 T2 T4 + M0 or + M0 M1
    still has open moves; with M0 M1 M2 it closes (floor 4).
- ~10:24 (12-10) **One-parity tower power for the 6-ring is impossible either way** (tfront/pow2_env.py per sticky
  pair, < 1 s each).  Odd towers T1 T3 T5: X0Pb T5 RB, X0Qb T1 observer, X1Pb T5 observer, X1Qb T3 RB, X2Pb T1 RB,
  but X2Qb has no option.  Even towers (12-10 05:50): everything but X0Pb.  Any single tower engine has one parity
  at a time, so it powers at most 5 of the 6 sticky classes of n4_27's ring.  With 10:24's centre fact: a
  mixed_screw-type front (one parity, rot180 centre half / integer) can share a symmetry axis only with 2-fold
  rings like the 6-ring, which it cannot fully power, while the 12-ring it can power (n4_35) has a rot90 centre it
  cannot share.  So a symmetric ring + one-parity tower front needs a different ring or engine geometry.
- ~10:28 (12-10) **Extension n4_36: the 6-ring at load 18 with a one-parity (odd) tower front** (s1t/hyb6.py: per
  body either drop the front RB or shed a front pad + relink; then a DFS over the individually clean 1-2 cell
  options of every open duty, with 2-fold images; 1.2 s).  DROP=X0: X0 / X3 drop their RB, X1 X2 X4 X5 shed
  (relbase.py a).  Front: mwwmmm H carry X0Qb@0, mmmwwm S carry X1Qb@1, mwwmmm S (2,2,1) carry X0Pb@3 and X1Pb@4,
  wmmmmw S RB power X0Pb, mwwmmm S observer power X0Qb, x2.  run_fs1.py 18: PASS 80/80 both orders (24.8 s /
  14.0 s); 17 fails (push limit exceeded at tick 2).  Banked as extension_bank/n4/n4_36.
  But the (2,2,1) carrier is enclosed again (s1t/open6.py: reach 1); the other four bodies are open (3-9 steps to
  x >= 8).  Other splits: DROP=X0,X1 clashes (X1Pb's only odd carrier, mwwmmm H moving into (3,3,1) at slot 0, hits
  every X1Pb power observer); relbase.py b's X2 shed leaves X2Qb with no carrier.  So on the 6-ring the X0Pb pocket
  blocks every one-parity front found so far.
- ~10:29 (12-10) n4_36 variant CH=b1 (X1 sheds relbase b's (2,2,2) -> (3,1,2), X2 sheds a's pad; DROP=X0): also
  solved with odd towers only and no X0Pb carry duty (4 front body pairs: X1Qb@1 mmmwwm S (1,1,3), X1Pb@4 mwwmmm S
  (2,3,1), X0Pb wmmmmw RB, X0Qb mwwmmm observer; 1.1 s).  But now X1Pb's carrier (2,3,1) is enclosed (open6.py:
  reach 1).  Its 2-fold image is X4Pb's carrier at (2,2,1), the cell next to it across the ring's symmetry axis
  (y = 2.5, z = 1), and every other neighbour adds a checker error.  So the pocket on the 6-ring's axis at
  (2, 2..3, 1) holds a carrier in every split tried (n4_32, n4_36, b1), and it is closed to the front.  Not verified
  in sim (same interface as n4_36 apart from which sticky the pocket serves).
  Why the pocket is closed (b1, X1Pb carrier (2,3,1)): +x neighbour (3,3,1) drags a moving source (a piston passes
  there at slot 0), (1,3,1) touches X1 / X4 glue, (2,4,1) / (2,3,2) are occupied by ring cells over the cycle,
  (2,3,0) moves into another group, and (2,2,1) is its own image's cell.
- ~10:36 (12-10) **Extension n4_37: the 12-ring at ring load 17 with an all-even-tower front.**  Both ways to reach
  18 at once: relbase12 (one front pad shed + one relink cell, 13 + 5) with the 12 front RBs (R at x == 3) also
  removed (s1t/norb12.py -> relbase12_norb.pkl: 12 cells, max load 17).  Carriers: `RING=relbase12_norb.pkl python
  sym12.py s12norb.pkl` adds n4_33's cells unchanged (mmwwmm S (1,0,3) X0Qb@0, mmwwmm S (1,2,4) X1Qb@1, wwmmmm S
  (2,2,1) X0Pb@3, wwmmmm H (2,4,2) X1Pb@4, x4 rot90; open 0, only power errors left).  Power: `RING=../s1t/s12norb.pkl
  python pow12sym.py ../s1t/s12both.pkl --words T0,T2,T4`: X0Pb T4 observer, X0Qb T2 RB, X1Pb T0 RB, X1Qb T2
  observer, X2Pb T0 observer, X2Qb T4 RB, x4 (power left 0, 2.9 s).  So the 24 power and 24 carry duties need no
  new cell positions: the two interfaces are independent.  run_fs1.py 17: PASS 80/80 both orders (52.3 s /
  52.8 s); 16 fails (push limit exceeded at tick 2).  Openness with rot90 images (tfront/open12.py, now PKL=):
  carriers F0-F3 9, 9, 7, 8 steps to x >= 9; power P0-P5 6, 4, 3, 5, 4, 5.  Banked as extension_bank/n4/n4_37
  (208 cells, 40 prescribed bodies, 64 front cells).  Front words: T0, T2, T4 only (mixed_screw_pl15's set; centre
  mismatch as before).  A closing front now has 2 rider slots of slack per ring body below 19.
- ~10:44 (12-10) **n4_37's 40 front bodies merged by word** (tfront/merge12.py: per quarter one body per (tower word,
  material), pieces joined by A* glue paths with rot90 images; 16 bodies: T2S 4 pieces, T0S 3, T0H 1, T4S 2).
  Two simulator facts the checker does not have, both found by tools/spacetime_trace.py:
  (1) only glue sticks.  A path that reaches a body's RB joins nothing: the RB is pushed along but does not pull the
  glue behind it (m12b: the T0S quarter body's observer piece stayed put at slot 2, "prescribed input failed",
  also at cap 30).  merge12.py now joins glue-glue components only.
  (2) new glue next to a ring piston sticks to it; joins keep off every piston / arm cell (per slot positions).
  One-group merges: T2S and T4S alone pass (natural True), T0S alone failed by (1).
- ~10:50 (12-10) **Extension n4_38: n4_37's front in 16 bodies.**  merge12.py with glue-only pieces (m12c.pkl):
  T2S 13 cells (+7 glue), T0S 16 (+11), T0H 1, T4S 16 (+12), x4 rot90.  run_fs1.py 17: PASS 80/80 both orders
  (45.9 s / 40.6 s); 16 fails (push limit exceeded at tick 2).  Banked as extension_bank/n4/n4_38.
  Six bodies (one per word and material, --full): a path between opposite quarters meets its own rot90 images
  (first at the axis orbit (0,5),(1,5),(1,6),(0,6), then further out), so merge12.py now bans the axis orbit and
  checks each A* branch against its own image orbit; with stalks to x >= 8 first (--via 8) the T2 quarters join
  (T2 S 74 cells: long), the T4 quarters do not within 5 s (via 8, 10, 11, xmax 16).  Not pursued further.
  Later (10:51): T4 first instead joins at --via 6 (T4 S 50 cells, 0.5 s), but then T2 does not join at via 6, 8,
  10 or 12 (xmax 16) within 5 s; the bans are S / H images of one path meeting head-on in x (into_other_group), now
  also excluded per branch.  The six-body front stays open; the 16-body front (n4_38) is the verified one.
- ~10:52 (12-10) Slot level for n4_37 / n4_38's words (tools/slot_closure.py --assign): T0 T2 T4 alone do not close
  (known); with one or two ring words they still do not (T0 T2 T4 + M0: M0@2, T2@0, T4@2 have no option; + M0 M1:
  M1@0, T2@0; + M1 M2: M2@4, T0@4; + M0 M2: M0@2, T4@2).  With all three ring words they close at 4 riders on every
  move of every body (no move left without an option).  So the even-tower front closes only if the ring carries
  some front pistons and the front some ring pistons, as with the odd towers (n4_34).  At 4 riders a ring body of
  12-13 cells is at 16-17, so slot level does not exclude a PL18 here; the merged front bodies (13-16 cells,
  n4_38) are too heavy to carry 4 riders, the 1-2 cell bodies of n4_37 are not.
- ~10:53 (12-10) **The even-tower front against n4_37's finished ring** (tools/slot_closure.py, new flags --given /
  --base / --cap): the ring's moves are driven already, its riders per moving slot are X0 1:3 2:5 4:3 5:5,
  X1 0:5 2:4 3:5 5:4, X2 0:4 1:5 3:4 4:5 (12 cells, s12both.pkl loads()).  With cap 6 (load 18) on the ring:
  the front words T0 T2 T4 close at **3 riders per front move** (OPTIMAL, 0.6 s); the ring then sits at 6 riders in
  its heavy slots (M0 2:6 5:6, M1 0:6 3:6, M2 1:6 4:6), carrying front hoppers there.  With cap 5 (ring stays at 17):
  no assignment.  So at slot level a PL18 with this ring and a three-word tower front is not excluded, and the front
  needs the ring's heavy slots, not only its light ones.  Command (in the tool's docstring):
  python tools/slot_closure.py T0 T2 T4 M0 M1 M2 --assign --given M0,M1,M2 --cap M0=6,M1=6,M2=6
         --base M0:1=3/2=5/4=3/5=5,M1:0=5/2=4/3=5/5=4,M2:0=4/1=5/3=4/4=5
- ~10:54 (12-10) n4_38's four quarter bodies are open to the front with their rot90 images (tfront/open12.py now takes
  any body prefix; PKL=../s1t/m12c.pkl): MT2S 9, MT0S 8, MT0H 9, MT4S 7 glue steps to x >= 9.
- ~10:58 (12-10) **Lighter quarter bodies?**  tfront/powopts12.py lists every clean power option per sticky on
  s12norb.pkl (words forced: X0Pb T4 O 9 options, X0Qb T2 R 11, X1Pb T0 R 23, X1Qb T2 O 11, X2Pb T0 O 17, X2Qb T4 R 21;
  1 s each).  tfront/pick12.py picks options and carrier images so that each word's slime pieces of one quarter lie
  close (Manhattan MST): best clean layout needs >= 10 glue cells in all (T4 1, T2 ~3, T0 ~6) against n4_38's 30.
  But merge12.py cannot join them: T4 joins (5 cells), T2 and T0 do not within 5 s (reach 840-880 cells), also with
  --loosep (glue may touch a ring piston where both move).  The carriers sit in the ring face at x = 1-2 and leave
  it only by 7-9 cell routes (open12.py), so the Manhattan bound is far too low: a quarter body with carriers costs
  about 13-16 cells, as in n4_38.  With 3 riders (slot level, 10:53) plus its ring carries that is 17-20: the
  front needs its carriers as separate light bodies, or carriers placed outside the ring face.
- ~11:00 (12-10) **Extension n4_39: n4_37 with light power bodies.**  pick12.py --nocarriers groups only the power
  cells (carriers stay 1-cell bodies): best MST T4 1, T2 0, T0 0 (picked total 3); merge12.py --merge none joins
  them: T2 S 4 cells (X1Qb observer (3,1,3), X0Qb RB (4,0,2), glue (4,1,2), (4,1,3)), T0 S 4 cells (X2Pb observer
  (4,5,2), X1Pb RB (5,3,2), glue (5,4,2), (5,5,2)), T4 S 7 cells (X0Pb observer (2,-5,5), X2Qb RB (4,-3,7), 5 glue);
  x4 rot90.  Front 28 bodies, 76 cells.  run_fs1.py 17: PASS 80/80 both orders (33.2 s / 46.1 s); 16 fails (push
  limit exceeded at tick 2).  Open to the front (open12.py): 5, 4, 7 steps.  Rebuild reproduces pp12m.pkl exactly.
  Banked as extension_bank/n4/n4_39.  With 3 riders per front move (10:53) these bodies would be at 7-10.
- ~11:02 (12-10) **What a PL18 front on n4_37's ring needs, at slot level** (slot_closure.py --given M0,M1,M2 --base
  as 10:53): with the carriers as separate bodies of their words (C0 = wwmmmm, C2 = mmwwmm beside T0 T2 T4) no
  assignment exists at ring cap 6 (load 18); cap 7 gives floor 5, cap 8 floor 3.  So the carriers must sit in the
  power bodies: one body per tower word and quarter, 3 riders per move (10:53), plus one ring sticky carried in one
  slot.  Budget per body at load 18: T2 (two Qb carriers + X0Qb RB + X1Qb observer) <= 14 cells: n4_38 has 13, fits;
  T4 (power only) <= 15: n4_39 has 7; T0 (X0Pb carrier (2,2,1), the S image of X1Pb's carrier (2,4,2), X1Pb RB,
  X2Pb observer) <= 14: n4_38's T0 S has 16 without the second carrier.  T0 is the open body.
- ~11:03 (12-10) T0 body attempt (spec 11:02): n4_39's T0 S power body (4 cells) + carrier (2,2,1) + the S image of
  X1Pb's carrier, (2,-3,2) (s1t/t0c.pkl, clean as pieces).  merge12.py --words T0S: from the power piece no join in
  5 s; growing from a carrier (--rootsmall, new) with --loosep joins one carrier with 11 glue cells (17 cells, over
  the 14 budget) and not the second.  Without --loosep nothing joins.  So the T0 body does not fit with these
  power cells; next would be T0 power options chosen next to the carriers' exit routes (powopts12.pkl has 23 + 17).
- ~11:05 (12-10) **How heavy may each front body be?**  slot_closure.py with the front bodies capped too
  (--cap T0=c,T2=5,T4=11 --base ...,T0:3=1/4=1,T2:0=1/1=1: the ring stickies they carry): T0 cap 2 still has an
  assignment, cap 1 none; T2 cap 4 also works.  So at load 18: T0 body <= 16 cells, T2 <= 14, T4 <= 10-ish.
  T0 tries: the two Pb carriers alone join with 11 glue (13 cells, s1t/t0k.pkl -> merge12.py --rootsmall); no X1Pb /
  X2Pb option has its power or glue cell next to that body (tfront/t0fit.py: 0 variants).  Joining carriers + chosen
  power options together (tfront/t0try.py, 16 pairs of options near the carrier route): 18-22 cells, best 19 that
  joins fully.  So the T0 body is ~3 cells over its budget with A* joins; a Steiner-optimal join is the next thing
  to try.
- ~11:06 (12-10) Odd phase of n4_37 (RING=relbase12_norb.pkl sym12.py --words mwwmmm,mmmwwm,wmmmmw): the carriers
  land on the same four cells as the even phase (n4_33 / n4_34 differ in words, not cells; my 11:05 remark that
  they sit elsewhere was wrong and is removed).  Power by odd towers (pow12sym.py --words T1,T3,T5): X0Qb has no
  option at all (X0Pb T5 RB, X1Pb T5 observer, X1Qb T3 RB, X2Pb T1 RB, X2Qb T3 observer), so on the 12-ring the
  load-17 interface needs even towers.
- ~11:07 (12-10) **The T0 body cannot fit: lower bound 18 cells.**  tfront/t0steiner.py: the cells where one glue
  cell of the T0 body (+ rot90 images) adds no checker error, with the loose piston rule (glue may touch a ring
  piston when both move), in x 1..7, y -8..6, z -4..6: 812 cells (2.9 s).  Node-weighted Steiner tree
  (Dreyfus-Wagner, 4 terminal groups: carrier (2,2,1), carrier (2,-3,2), any X1Pb RB cell, any X2Pb observer cell
  of powopts12.pkl touching a tree glue cell): **16 tree cells + 2 power cells = 18** (budget 16).  The free set is a
  relaxation (single cells, loose rule, pair clashes ignored), so 18 is a lower bound for this body.  At 18 cells
  the T0 body has no rider room (it already carries X0Pb at 3 and X1Pb at 4: 19).  Splitting it (carriers-only
  body C0 + power-only T0, caps from their cell counts) has no slot-level assignment at ring load 18
  (slot_closure.py ... C0=wwmmmm --cap C0=5,T0=14,...: none).  So **n4_37 as built (T2 carries the Qb, T0 both Pb) with
  an even-tower front of one body per word and quarter cannot give PL18**; a PL18 front needs other carrier cells for
  X0Pb / X1Pb or a different front word for them (11:12: another word assignment on the same cells is not excluded).
- ~11:12 (12-10) **Another carrier assignment on the load-17 ring** (s1t: RING=relbase12_norb.pkl python sym12.py
  s12norb_t4.pkl --words mmmmww,mmwwmm,wwmmmm): T4 carries both Qb (mmmmww S (1,0,3), (1,2,4)), T0 carries X0Pb
  (wwmmmm S (2,2,1)), T2 carries X1Pb (mmwwmm H (2,4,2)); same cells, so the T0 body loses one carrier.
  Slot level (slot_closure.py with base T4:0=1/1=1, T2:4=1, T0:3=1, ring cap 6): rider caps 3/3/3 work (bodies
  <= 15 cells each), also 2/4/4, 4/2/4, 4/4/2, 2/3/4; 2/2/2 and 2/4/3 do not.
  Steiner bounds, each body alone (tfront/stbound.py, the general form of t0steiner.py; power options recomputed on
  this design, powopts12.pkl; the even-phase options are kept as powopts12_even.pkl): **T0 10, T2 12, T4 14**, all
  within 15.  So this assignment is not excluded.  Built one after another (stbound.py --build: greedy Steiner over
  the free cells, power cells checked against the bodies already built) they clash: T2 first (12 cells, clean) leaves
  no reachable clean X2Qb power for T4; T4 first (12 cells, clean) leaves no clean X0Qb power for T2; T0 first
  (10 cells) pushes T2's bound to 20.  The three bodies compete for the same cells near the quarter's front face.
  Open: a joint layout (all three trees at once, or T2's scarce power cells (X1Qb 3 options, X0Qb 6) fixed first).
- ~11:13 (12-10) Joint layout tries for 11:12 (stbound.py --avoid S1,S2: keep a tree off other stickies' power cells
  and their neighbours, all images): T2 first avoiding T4's power cells: 12 cells, clean; then T4's bound over what
  is left is 19 (alone 14), also with avoid of T0's power cells.  T4 first avoiding all other power cells: 17 cells
  (bound 18), then T2's X1Qb power is unreachable.  So in one quarter the T2 and T4 bodies do not both fit their
  budgets (<= 15-16) with greedy order; only an exact joint search (all three bodies' trees at once) could still say
  yes, and the crowding suggests no.  Stopping this line at the deadline; handoff updated.
- ~11:15 (12-10) Hybrid carrier words on the load-17 ring (s1t/s12norb_e.pkl: carriers as s12norb.pkl except quarter
  F3, taken from s12norb_t4.pkl): slot level (tools/slot_closure.py --cap) closes only with caps 3/3/3; Steiner bounds
  T2 18 (over budget), T0 10, T4 5.  Four more mixed assignments built (s1t/s12norb_{aba,abb,baa,bab}.pkl, each with
  only the 24 power errors), not evaluated: no Steiner bounds or sims.  Work stopped here.
- Wrap-up written 2026-12-12 21:46 (the 11:59 wrap-up was not done on 12-10).  Final state: strict record PL19
  (bank/pl19/push_pull_mmwmmw_tight6.flyer, _tight12.flyer, 80/80 at 19, fail at 18).  Best interfaces with
  other-word fronts: extension_bank/n4/n4_37, n4_38, n4_39, ring load 17, 80/80 both orders, fail at 16; their fronts
  are prescribed T0/T2/T4 tower bodies, not driven.  No closed PL18.  Open: exact joint T0/T2/T4 tree search per
  quarter for the alternative carrier words (11:12), the four unevaluated mixed assignments, the six-body front.
