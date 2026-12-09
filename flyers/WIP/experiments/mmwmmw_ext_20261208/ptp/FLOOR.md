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
| predecessor class | R1{2,3}, R2{5} |

The O segment always contains u4: a contact that exists at u3 still exists at u4. So every cover built from
owner and successor alone is {O,S1,S2}, which carries u4 twice.

Class-average riders are then 4/6/4/6 (both PL19 rings, `segs_of.py`). Some body therefore has 6 riders in a
move, and PL18 would need 12-cell bodies.

## 2. 13 cells are forced with owner + successor carriers
Only two columns touch both lanes of a body: its core column K and its free column S.

Positions relative to the owner, at the starts of u0..u5, on the pusher side (the sticky side is the same + 4):

| carrier | positions |
| --- | --- |
| O | -2 (static) |
| S1 | -2, -3, -3, -2, -3, -3 |
| S2 | -2, -2, -1, -2, -2, -1 |
| R1 | -2, -2, -3, -2, -2, -3 |
| R2 | -1, -1, -2, -1, -1, -2 |

- The pusher RB sits at K@-1. S2, R1 and R2 would sit on it or beside it while their own body moves. So K hosts
  only O and S1, and S2 must be in S.
- O in S@-2 would collide with S2, so O is K ext (K@-2). The same argument puts the stickies' O carrier at K@+2.
- The pads (S1 and S2 on each side) are the successor's cells in the owner's S column. For one body: 4 pads in its
  predecessor's S column, attached to its own K.
- Fixed cells: 2 contacts, 2 RBs, K ext, K@0 (links the contacts), K@2 and 4 pads = 11.
- The pad pairs (a-1, a) and (a+3, a+4) leave a 2-cell gap. The RB at K@-1 cuts K ext off from K@0. For every
  offset a that costs 2 more cells: K@1 plus one pad-column cell, or two pad-column cells.
- Total: 13 cells. The router's unconnected optimum is 10 cells / load 16, and connected it is 13.

## 3. Predecessor carriers always cost a bridge
Covers with fewer riders exist:

| cover | riders per move |
| --- | --- |
| {O,S1,R2} or {S2,R1} | 4/4/4/4 |
| pushers {O,S1,S2} + stickies {O,R1,R2} (hybrid; invalid, uses R2) | 5/5/5/5 |

All of them need a body of class o-1 to put cells in the owner's S column.

- **Ring links.** Each ring link carries one way only (K_B ~ S_A and K_A ~ S_B do not fit). Every body needs a
  foreign carrier, so all links point the same way: 4/6/4/6 or 6/4/6/4. Extra carriers must come from links between
  bodies that are not ring neighbours.
- **Attach via K.** Every K touching S_pred and S_Y (Y of class +1) forces a 4-block square cluster, and its
  classes contradict mod 3 (`../hyb/hring.py`; no layouts at N = 6, 9).
- **Attach via the carrier's own pads.** This needs S-S contacts. An S has one free side besides K_succ, so the
  contacts pair up, which again contradicts mod 3.
- **With bridges.** Hybrid: 14 cells + 5. {O,S1,R2}: 15 + 4 (K ext loses its cheap join). Both give 19.
- **R in K is ruled out.** It collides with the RB or drags it.
- **R2 is never valid (found 12-09 ~20:06).** Its contact from u5 lasts into u0, and the predecessor moves at the fire
  slot (offsets piston - carrier 0, 0 at slot starts f-1, f; `plates/power.py` offsets).  So it can drag the unfired
  piston, which is the checker's fire-slot rule.  That leaves O{3,4}, S1{2}, S2{4,5}, R1{2,3}.  u5 needs S2, so the
  only 4-carry cover is {S2,R1}, which has no home (R1 collides with S2 in S, and with K@1/K@2 on the sticky side
  in K).  The {O,S1,R2} counts above are moot; the floor is unchanged.
- **Valid covers with fewer riders (`tools/carry_table.py`, 20:11).** Without R2 and with all four pistons on the
  same cover, every cover still gives 4/6/4/6.  The exception is {R1,S2}, which has no home.
  Mixing covers between pushers and stickies:
  - pushers {R1,S2} + stickies {O,S1,S2}: 4/5/4/5;
  - pushers {R1,S2} + stickies {O,R1,S2}: 5/5/5/5.
  Both put the predecessor's R1 cell in K at -2/-3, next to the pushers' RB at K@-1, which drags it.  So the pushers
  need power from elsewhere:
  - A predecessor observer in K@-1 is next to the owner's K@0 at the start of slots where only the owner moves, so
    the owner's glue drags it.
  - The owner's RB in S@-1 collides with the S2 pad.
  - Joining the contacts without K@0 costs 3 cells.
  No layout under 19 was found.

## 4. Other ideas checked
- **Third-party pusher power** (so that K@-1 becomes glue and the body drops to 12 cells). A neighbour's RB in S
  meets the pusher in slots where it must stay retracted.
- **Push-push, pull-then-push.** These reach 5 riders, but the second consecutive push sits at the same offset at
  both slot starts. Owner power therefore fires it a slot early, and a successor RB swings onto the contact and is
  dragged.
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
  are still moving in tick 2s+2's power stage, so they get no power.  Every pull slot carries u5 riders (only S2 / R2
  cover u5), so the delay spreads to the whole ring.  The banked flyers with odd-tick actions are the mv4 family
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
words, which have other carry segments, or predecessor-type carriers can change the count.

## 6. What is still open
- Any design outside this family:
  - other powering (carriers of other words; rods and observers are counted in section 4), or
  - front bodies of other words, driven by the ring, that carry ring pistons (waiting for the user's ruling; engine-towed plates
    do not count).
- The cell count assumes the push-then-pull lane (pusher at x0-1, sticky at x0+3, contact at x0) and RB power.
