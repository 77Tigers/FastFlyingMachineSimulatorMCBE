# Why push-then-pull mmwmmw rings stop at PL19

Record: `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` and `push_pull_mmwmmw_tight12.flyer`.
- Each is 13 cells per body plus at most 6 riding pistons per move.
- Both pass 80/80 at PL19.
- The 6-ring fails all 80 samples with its push limit set to 18.

This note collects the argument from `../NOTES.md` (12-09, 18:08-18:40).
"Model" below means the slot model in `tools/spacetime.py`: the race rule, the carrier rule and drags_moving_source.

## 1. Carry segments (rider model)
A piston that fires at slot f is frozen at f and f+1. It moves at u = 2..5, where u = t - f.

A body of class k moves in every slot except those with t = k (mod 3). A carrier keeps a constant offset to the
piston only while both move or both rest. So a contact that starts at some slot lasts until one of them moves alone.

For push-then-pull pistons this allows only five contact segments (`segcover.py`, `tools/segs_of.py`):

| carrier | segments |
| --- | --- |
| owner | O{3,4} |
| successor class | S1{2}, S2{4,5} |
| predecessor class | R1{2,3}, R2{5} (R2 invalid, section 3) |

The O segment always contains u4: a contact that exists at u3 still exists at u4. So every cover built from
owner and successor alone is {O,S1,S2}, which carries u4 twice.

Class-average riders are then 4/6/4/6 (both PL19 rings, `segs_of.py`). Some body therefore has 6 riders in a
move, and PL18 would need 12-cell bodies.

## 2. 13 cells are forced with owner + successor carriers
Only two columns touch both lanes of a body: its core column K and its free column S.

Positions relative to the owner, at the starts of u0..u5, on the pusher side (the sticky side is the same + 4):

| carrier | positions |
| --- | --- |
| (pusher itself) | -1, -2, -3, -2, -2, -2 |
| O | -2 (static) |
| S1 | -2, -3, -3, -2, -3, -3 |
| S2 | -1, -2, -2, -1, -2, -2 |
| R1 | -2, -2, -3, -2, -2, -3 |
| R2 | -1, -1, -2, -1, -1, -2 |

Every successor-class cell moves s, s-1, s-1, s, s-1, s-1 and every predecessor-class cell p, p, p-1, p, p, p-1
(owner rests at u2, u5; successor at u0, u3; predecessor at u1, u4).  The S2 row was corrected on 12-09 20:21; it
read -2, -2, -1, ..., which does not touch the pusher at u5.  The argument below did not use the wrong row.
Reproduce the table with `python tools/carry_table.py M0 M1 M2 --fire 1 --pos M0` (add `--sticky` for the +4 side).

- The pusher RB sits at K@-1. S2, R1 and R2 would sit on it or beside it while their own body moves. So K hosts
  only O and S1, and S2 must be in S.
- O in S@-2 would collide with S2, so O is K ext (K@-2). The same argument puts the stickies' O carrier at K@+2.
- The pads (S1 and S2 on each side) are the successor's cells in the owner's S column. For one body: 4 pads in its
  predecessor's S column, attached to its own K.
- Fixed cells: 2 contacts, 2 RBs, K ext, K@0 (links the contacts), K@2 and 4 pads = 11.
- The pad pairs (a-1, a) and (a+3, a+4) leave a 2-cell gap. The RB at K@-1 cuts K ext off from K@0. For every
  offset a that costs 2 more cells: K@1 plus one pad-column cell, or two pad-column cells.
- Total: 13 cells. The router's unconnected optimum is 10 cells / load 16, and connected it is 13.

## 3. Predecessor carriers do not help
The five segments are not all usable.  R2 is never valid (found 12-09 ~20:06):
- its contact lasts from u5 into u0, while the predecessor moves at the fire slot;
- so the predecessor can drag the piston before it fires (the checker's fire-slot rule);
- `tools/carry_table.py` marks such segments `!`.

That leaves O{3,4}, S1{2}, S2{4,5} and R1{2,3}.  Only S2 covers u5, so every cover contains S2.

| cover (pushers / stickies) | riders per move |
| --- | --- |
| {O,S1,S2} / {O,S1,S2} (the PL19 rings) | 4/6/4/6 |
| {R1,S2} / {R1,S2} | 4/4/4/4 |
| {R1,S2} / {O,S1,S2}, or the reverse | 4/5/4/5 |
| {R1,S2} / {O,R1,S2} | 5/5/5/5 |

Every cover below 4/6/4/6 needs R1: a predecessor-class cell at -2/-3 (pusher side) or +2/+1 (sticky side) next to
the owner's lanes.
- **R1 in the S column** sits on the S2 pad: same cells at u0, u1, u3 and u4.
- **R1 in K, pusher side:** it is next to the pushers' RB at K@-1 while its own body moves, so it drags the RB.
  Moving the pushers' power does not work:
  - a predecessor observer in K@-1 touches the owner's K@0 at the start of slots where only the owner moves, and
    the owner's glue drags it;
  - an owner RB in S@-1 meets the S2 pad;
  - joining the contacts without K@0 costs 3 cells.
- **R1 in K, sticky side:** it sits on K@1/K@2 and next to the stickies' RB.  A hard-powered glue cell cannot replace
  that RB, because it touches the firing sticky while its body moves.  So each sticky needs its own observer
  (2-3 cells each).
- **R1 in a lane's outer column** serves one lane only: 4 cells instead of 1-2, plus a bridge to the successor's
  lanes.
- **Ring links.** Each ring link carries one way only (K_B ~ S_A and K_A ~ S_B do not fit), so every R carrier is a
  link between bodies that are not ring neighbours.  Bridge-free versions are impossible: every K touching two S
  columns forces a square cluster whose classes contradict mod 3 (`../hyb/hring.py`, none at N = 6, 9; the proof is
  in ../NOTES.md ~18:33).

No layout below 13 + 6 was found.  (The earlier "{O,S1,R2} 15 + 4" and "hybrid 14 + 5" counts used R2.)

## 4. Other ideas checked
- **Third-party pusher power** (so that K@-1 becomes glue and the body drops to 12 cells). A neighbour's RB in S
  meets the pusher in slots where it must stay retracted.
  The K column fails the same way (12-09 20:21).  A block moved in tick t is "moving" only in the power stage of t+1,
  so a carried pusher is powered at every slot start it touches an RB.  A predecessor RB at K@-1 (p = -1) meets the
  pusher at u0, and again at u5 (both at -2): it fires a slot early.  A successor RB (s = -1) meets it at u1, u4 and
  u5.  An RB behind the pusher in its own lane lands on it (owner, predecessor) or powers it (successor) at u1.
- **Push-push, pull-then-push.** These reach 5 riders, but the second consecutive push sits at the same offset at
  both slot starts. Owner power therefore fires it a slot early, and a successor RB swings onto the contact and is
  dragged.  Correction (12-10 07:13-10:16): firing a slot early is harmless if both pushers are powered by the owner's RB
  and either may go first (a pusher pool): the first push drags the other pusher along with X, and it fires at the
  next slot (checked in the simulator, ../pooltest.py).  The cost moves to carrying: both pushers lose 1-2 blocks
  on X per run and need foreign carries in X's rest slots.  On paper a 12-cell body plus about 4 foreign carrier
  cells, which neighbours cannot supply from their own cells (an x-offset sum around the class cycle), so about
  16 + 5 (../NOTES.md 07:19, 10:14).
- **Pull-pull.** The first sticky extends in a rest slot: same problem.
- **RB as the contact.** An RB at P@0, with glue at P@1, powers the pusher at u0 only, but the sticky moves to +4
  and the body becomes 15 cells.
- **Rod power through glue.** A stationary rod hard-powers the glue cell it faces, and that glue then powers
  every adjacent piston (`SIMULATION.md`, power stage). So K@-1 can be glue powered by a rod beside it, and the
  pushers still see power only at u0. K ext then joins K@0 directly, but the cells only move around:
  - the RB is replaced by K@-1 glue plus the rod;
  - K@1 (the pad gap) is still needed, because a rod or RB is not sticky and does not link K@0 to K@2.
  Total: 13 cells again (hand count, not built).
- **Observer-powered pushers** (as in extension n4_25, where they bring a plate from 11 to 8 cells).  K@-1 becomes
  glue and the body has 12 own cells.  But the owner rests just before its pushers fire, so the observer must sit on
  a neighbour that moves then, and every body hosts one observer: 13 again.
- **Odd-tick pulls (breaking the u4 race).** At its pull slot a body carries 6 riders: its own two pistons at u4,
  which the successor carries too, and the predecessor's four (S1 at u2, S2 at u5).  The u4 pistons are a race:
  if the successor moves first they leave with it, and the pull moves 13 + 4 = 17.  To decide that race, delay the
  pull by one tick: keep the sticky powered at tick 2s by a successor RB that moves at 2s, so it retracts at 2s+1.
  It fails on the S2 riders.  They ride this pull at u5 and fire in the next slot (tick 2s+2).  Moved at 2s+1, they
  are still moving in tick 2s+2's power stage, so they get no power.  Every pull slot carries u5 riders (only S2
  covers u5), so the delay spreads to the whole ring.  The banked flyers with odd-tick actions are the mv4 family
  (PL43-49).
- **Mixed runs per body.** The best is 6 riders.
- **Shared RBs.** Only a same-class body 4 blocks behind can share one. Those chains cannot close, so not every
  body saves a cell.

## 5. Extra mmwmmw bodies (helpers) do not help
Let class k have n_k bodies, all using owner + successor covers {O,S1,S2}.

In slot c+2, the class-c bodies together carry:
- 2 n_c riders from their own pistons (O), and
- 4 n_{c-1} riders from class c-1 pistons (S1 + S2).

So their average in that slot is 2 + 4 n_{c-1} / n_c. The ratios n_{c-1} / n_c multiply to 1 around the three
classes, so some class has a ratio >= 1 and averages >= 6 riders.

A body with 6 riders in that slot needs its own 2 riders plus 4 pads, which means 13 cells (section 2). So
adding mmwmmw bodies anywhere (front, side, extra rings) cannot reach PL18 with this template. Only bodies of other
words, which have other carry segments, or R1 carriers (section 3) can change the count.

## 6. What is still open
- Any design outside this family:
  - other powering (carriers of other words; rods and observers are counted in section 4), or
  - front bodies of other words that carry ring pistons: **ALLOWED and WANTED by the user (12-09 20:25)**; engine-towed plates
    do not count).
- The cell count assumes the push-then-pull lane (pusher at x0-1, sticky at x0+3, contact at x0) and RB power.

## 7. Front bodies of other words (12-09 20:25 to 12-10 05:07)
The user's ruling lets front bodies of other words carry or power ring pistons.  The ring then gets cheap:

| extension (`flyers/extension_bank/n4/`) | ring keeps | ring load |
|---|---|---|
| closed PL19 ring | everything | 19 |
| n4_27 | all but the 6 front RBs | 18 |
| n4_26 | all but the K ext and S1 pusher pads | 15 |
| n4_28 | the cells at x <= 1 | 14 |
| n4_29 | n4_26 and n4_28 together: victims, links, rear RB | 10 |
| n4_30 / n4_31 | as n4_27, powered by tower-word bodies (six words / four words, 8 bodies) | 18 |
| n4_32 | everything but one front pad per body, relinked by one new cell (13 cells, both RBs) | 18 |
| n4_33 | n4_32's change on the 12-ring; carriers: 16 one-cell even-tower bodies, open to the front | 18 |
| n4_34 | n4_33 for the other tower phase (carriers mwwmmm, mmmwwm), 16 one-cell bodies | 18 |
| n4_35 | n4_27's change on the 12-ring; 24 two-cell power bodies of T0, T2, T4 only | 18 |
| n4_36 | 6-ring: X0 / X3 drop the RB, the rest shed a pad; front of odd towers only (X0Pb carrier enclosed) | 18 |
| n4_37 | 12-ring: every body sheds a pad AND drops the RB; 40 front bodies of T0, T2, T4 only, all open | 17 |
| n4_38 | n4_37 with the front merged to 16 bodies (one per word and material per quarter) | 17 |
| n4_39 | n4_37 with light power bodies (4-7 cells, one per word per quarter) + 16 one-cell carriers | 17 |

**n4_37's load-17 interface, 12-10 11:07:** at slot level an even-tower front of one body per word and quarter closes
against this ring at 3 riders per move if the ring takes front hoppers in its heavy slots (ring 18); the front
bodies may then have T0 <= 16, T2 <= 14, T4 ~10 cells.  T2 fits (13, n4_38), T4 fits (7, n4_39), but the T0 body
(both Pb carriers + X1Pb RB + X2Pb observer) needs >= 18 cells (Steiner bound over its clean cells,
tfront/t0steiner.py), and splitting it has no slot-level assignment.  So n4_37's carrier words give no PL18 with that
front.  With the same cells but T4 carrying the Qb, T0 X0Pb and T2 X1Pb (11:12) the bodies' bounds are 10 / 12 / 14,
all within budget alone; built one after another they clash (open: a joint layout).

All fifteen extensions pass 80/80 in both orders, but their front bodies are prescribed inputs.  A record needs those
front bodies driven by a closed front whose own load is <= 18 (n4_37: the ring itself is at 17).  Every attempt to close one fails:

- **Tower engines (the only cheap 3.333 engines: PL15-18, all tower class).**  A tower T_w powers fire slot w+2 with
  an RB and w+3 with an observer, so one even-window engine covers all six slots in time.  It does not cover them
  in space.  Behind mixed_screw_pl15 (the only engine with room: rear hosts at load 13-15), the n4_27 ring gets at
  most 6 of its 12 stickies powered, at any phase, even with 3 finger cells.  That holds with the ring's materials
  swapped, which brings the engine one block closer (`../tfront/`).  Each ring body's single front RB powers both
  of its own stickies, so a body is relieved only if both are covered.  No phase covers both stickies of any body.
  Two engines do not fit: each is 12 x 17 in (y, z) against the ring's 6 x 5 face.
- **wmwmmm-class engines (the helper words).**  A closed one exists: `flyers/bank/pl56/wmwmmm_screw6.flyer`, a
  six-phase screw of all six rotations, 80/80 at PL56.  W bodies never carry a piston alone, and each touches four
  others (octahedron).  The octahedron and K4 have no 2-fold symmetric planar layout, and a cube layout has no
  2-fold symmetry either.  So grid layouts force spread-out bodies (skeleton MST 23-28 join cells).  Counting says
  a W body costs >= ~15 cells + 5 riders.  See `../screw6w/README.md`.
- **Driving the helpers from the ring itself (n4_29 has 8 spare load per ring body).**  At contact level 23 of 25
  helpers can be carried by their neighbours.  f_X0Qb and f_X3Qb cannot.  The greedy drives (`../hring/drive.py`)
  fail on lane room, not on contacts.
- **The ring carrying its own open duties (n4_33 / n4_34, 12-10 07:09, `../s1t/ringself12.py`).**  The spare fits
  exactly (2 at class 0's slots 1, 4, 1 at class 2's slots 0, 3, against 1, 2, 1, 2 duties per three bodies), and
  9-14 ring cells per duty carry it with no checker error.  But a duty slot is the first slot of the spare body's
  two-slot run: carrier and sticky still touch at the next slot start, where the carrier moves again, so the sticky
  is charged in its heavy slot (19).  A second mmwmmw ring in front fails the same way.

**Which single change brings a ring body to 18?** (12-10 05:45, `../s1t/`)
- Its worst move has 6 riders, so it needs 12 cells, or 13 cells and 5 riders.
- 12 cells: drop the front RB (n4_27).  Then the two stickies need outside power.
- 5 riders: drop one pad cell that carries the predecessor's two stickies (or pushers) in that body's worst slots
  (`../s1t/shed1.py` lists them; the body drops to 12 + 5 = 17).  In X1, X2, X4 and X5 the front pads are the only
  glue link to K@+2 and the front RB, and X2Qb / X5Qb cannot be carried from outside at u2 or u5.  So every connected
  pad shed is at the rear (as in n4_26), which puts helper bodies in the back.
- Correction (06:29, `../s1t/relink.py`): a split pad shed can be repaired with one new glue cell, so the body stays
  at 13 cells with 5 riders.  This works for every front pad of X1, X2, X4, X5 and for X0 / X3's own sticky carrier
  (2,0,1).  The open duties are then 12 single-slot sticky carries at u2 / u3, which six front cells of two words
  (mwmmmw, mmwmwm) take: n4_32, no front power at all.  But X0Pb / X3Pb's open carry (slot 4) can only sit at (1,2,1) or
  (2,2,1), which is enclosed for every word (`../s1t/encl.py`), so n4_32's front can never be connected to an engine.
  On the 12-ring the same change leaves every carrier open (n4_33, two even tower words only), so the 12-ring with
  an even-tower front engine is the open route for front carriers.
So for a front-only closure the front RB is still the cell to drop (n4_27, front power); one pad + relink (n4_32,
front carriers) reaches 18 only with an enclosed carrier.  Both fronts need four W words to close (K4, rider floor 5; no 2- or 3-word set closes,
and the ring's light-slot spare is never usable by exact single-cell carriers, `tools/contact_plans.py --cap`).

**Power words** (`../tfront/pow2.py`, 2-cell bodies, glue on any side): X0Pb needs T5 (or wmmmwm, wmwmmm, M0); every
other sticky can be powered by T0, T2 or T4 (RB or observer).  n4_31 uses T0, T2, T4 and T5 only, with same-word
cells merged into 8 bodies.  At slot level these four words close with one more word, mwmwmm (rider floor 5);
with T1 and T3 instead, every piston is rigid (the prism, floor 4, 12 bodies).

**So PL18 needs one of:**
1. a tower engine of the n4_31 front bodies (T0, T2, T4, T5, each twice, feet fixed at the ring) plus a mwmwmm pair
   (hoppers with 2-3 carriers each) or plus T1 and T3 pairs (all rigid, the six-tower prism, each body in 6 lanes),
   with every body at load <= 18.  A first six-tower screw (`../tscrew/`) is far from cheap;
2. a helper drive with lanes designed with the ring, not added greedily afterwards;
3. a 4-body W cluster per half ring (K4 is planar; with no time-shift symmetry the 01:35 layout argument does not
   apply) whose bodies stay <= 13 cells at 5 riders.  A one-sheet-per-body stack has no layout (`../screw6w/sheet4.py`).

4. a tower engine in front of the 12-ring (n4_33: 16 one-cell carriers of wwmmmm / mmwwmm; n4_34: the same for the
   other tower phase, mwwmmm / mmmwwm; all open to the front; n4_35: the 12-ring's 24 stickies powered by 2-cell
   bodies of T0, T2, T4 only, all open to the front, 3-6 cells to x >= 9).  Tower parity is relative to the engine's start phase, so any tower engine can serve either.  Towers
   of one parity close at slot level only with two more words (floor 5, e.g. T1 T3 T5 + T0 + mmwmwm).  The cheap
   tower-only engines (mixed_screw_pl15, screw6_pl18, openplus6_pl18) close with pusher pools instead (power
   windows, several pushers riding one victim, the schedule changing from cycle to cycle: ../NOTES.md 12-10
   06:52-06:54), which neither slot_closure nor contact_plans models.  mixed_screw_pl15 as placed is 3-8 cells from
   the carrier cells, and the PL18 engines have no spare load.  n4_34's T3 cells sit inside the ring's hollow and
   its T1 cells outside the corners (NOTES 07:11), so the front would be many small bodies.  mixed_screw_pl15 has exactly
   n4_35's words and about 3 spare load per push, but its rot180 centre is half a block off the ring's, so a joint
   placement is not symmetric, and 3-6 finger cells exceed that spare.  More generally (NOTES 10:24): a rot90 ring's centre is never
   of mixed_screw's half / integer type, and on the 6-ring (which can share it) one tower parity powers at most 5
   of the 6 sticky classes (even: all but X0Pb; odd: all but X2Qb).  Mixing RB drops and pad sheds gives a
   one-parity (odd) 6-ring interface (n4_36), but its X0Pb carrier (2,2,1) is enclosed again.  Every split tried
   leaves a carrier in the pocket on the 6-ring's axis at (2, 2..3, 1) or a clash (even towers: X0 must shed its
   own carrier, enclosed; odd: DROP X0 / X0+X1 and both shed choices; ../NOTES.md 10:28-10:29).

None of these is a small search.
