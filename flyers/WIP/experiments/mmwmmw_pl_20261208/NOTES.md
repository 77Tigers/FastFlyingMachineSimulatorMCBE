# Notes: mmwmmw back loop at low PL (2026-12-08)

## Load law
Every piston fires once per 6-slot cycle (frozen in its fire slot and the next, moves +1 in the other 4), so each
body needs 4 actuations and average load = blocks / bodies.  PL22 pull_twice: 64 blocks / 3 bodies.

## Why mmwmmw is hard
A rigid pusher/sticky needs its host still in 2 consecutive slots; mmwmmw bodies never rest twice in a row, so
every piston they own is a hopper with >= 1 foreign carry per cycle.  Front hosts with a 2-rest window carry
rigid pistons for free.

## Tower design (this session)
V (rests r, r+3) + F (window {r+1, r+2}): F's pusher CP fires at r+1 behind V's tab, F's sticky CS extends at r+1
in front of it and pulls at r+2 (RB on V powers both at r+1 only; V's move switches CS off).  V's other run:
Qa (fires r+4, RB on V, home only then) and Qb (fires r+5, V's own observer pulse).  F's 4 moves (r+3..r+6) by a
random-order hopper column around F's RB, spent hoppers carried by V in F's window and by an F hub at rel -2.

## All-hopper ring (pure mmwmmw back loop), 10:30-
Every body is class r (rests r, r+3) and is pushed by its own 4 hoppers: Pa fires r+1 (RB), Pb r+2 (own observer
pulse), Qa r+4 (RB), Qb r+5 (observer). Slot s = t - r. Movers per slot in body k's frame: own s1 s2 s4 s5;
C = class k+1: s2 s3 s5 s0; E = class k+2: s0 s1 s3 s4.

Piston x relative to its owner (contact cell x = 0), by s0..s5:
  Pa -2 -1 -2 -3 -2 -2   Pb -2 -1 -1 -2 -2 -2   Qa -3 -2 -2 -2 -1 -2   Qb -2 -2 -2 -2 -1 -1
relative to C (owner - 1 at s1, s4) and E (owner - 1 at s1 s2 s4 s5) likewise.

### Sequential pushes (the bug in the first routed flyer)
The simulator runs the pushes of one tick one at a time in random order, and the moved blocks are immovable
(`moving`) for the rest of the tick. So: (1) nothing may move into a cell of another moving group (that group may not
have moved yet); a piston touched by two moving groups is fine (the second finds it immovable); (2) a piston is
state 0 (movable) in its fire slot until it fires: no foreign moving glue may touch it then. In the slot after, it is
extended / retracting (states 2, 3), immovable for the whole moving tick: contact is harmless.
Consequence: a piston carried at f-1 by a body that also moves at f still touches it at f (both moved +1). So the
carrier in slot f-1 must rest at f. Pa (f = s1) needs its s0 carry from C; Qa (f = s4) its s3 carry from C.
Two classes cannot do it (proved infeasible by CP-SAT core: ('carry', 4, 'Qa1') + ('unfired', 5, 'Qa1')).

### Carrier plan with exactly 4 riders per push (load = cells + 4)
  Pa: C glue lateral at C-local x -2 (s5, s0) + E glue lateral at E-local -3 (s3, s4)
  Pb: E glue lateral at -2 (s0, s1) + own glue lateral at -2 (s4, s5)
  Qa: C at -2 (s2, s3) + E at -3 (s0, s1);   Qb: E at -2 (s3, s4) + own at -2 (s1, s2)
(E glue at -2 next to Pa / Qa is forbidden: it touches them in their fire slot.) Each push then carries 4 pistons:
s1, s2: own Qb, C-role Qa(k-1), E-role Pa(k+1), Qb(k+1); s4, s5: own Pb, Pa(k-1), Pb(k+1), Qa(k+1).

## Rider count of a lifecycle; push-then-pull (14:40)
Handoff rule: a piston carried by X at t and by Y at t+1 needs X resting at t+1 (else X still touches it) and Y
resting at t (else Y already touched it at t: both moved +1).  With the three mmwmmw classes every body moves in
runs of 2 (class r: (r+1, r+2), (r+4, r+5)) and every slot is the end of one run and the start of another, so a
piston fired at f (frozen f, f+1, moves f+2..f+5) has forced carriers: the run (f+2, f+3) then the run (f+4, f+5).
Each run then carries exactly 4 pistons: ideal riders = 4.

Pull-twice (PL22): sticky pulls at w+1 (first slot of the victim's run), the victim moves again at w+2 and its
contact sits right behind the sticky's face -> the victim touches its own sticky while the designated carrier also
does: +1 rider on 2 of each body's 4 pushes.  Floor = cells + 5 (PL22 = 17 + 5).

Push-then-pull: each run of the victim starts with a push (Pa r+1, Qa r+4) and ends with a sticky pull (Pb r+2,
Qb r+5; the sticky extends in r+1 while the victim is being pushed).  The victim rests right after the pull, so no
victim contact on its stickies; Pa and Pb can share one lane and one contact cell (Pa at c-1, sticky at c+3).
Riders = 4, load = cells + 4.  layouts.pp3: no-connectivity floor L16 (cells 10-12) vs PL22's 17 + 5.
(route2 bug fixed: pull roles whose pull slot is 0 used the wrong frame -> earlier ring3pp pull results invalid.)
