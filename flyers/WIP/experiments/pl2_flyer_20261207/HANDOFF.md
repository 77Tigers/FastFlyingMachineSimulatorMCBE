# PL2 flyer: handoff (read with CHECKLIST.md)

Goal and stopping condition: see CHECKLIST.md. Deadline file `.claude/deadline`; extend it if not done.

## STATUS 2026-12-08 (final 05:45, first written 05:13 (read first; older status below)
- **No PL2 flyer yet.** Stopping condition not met (no real-sim PL2 flyer, no Lean impossibility).
- Lean (general sim.rs model unless noted), all build: `Formal/PL2/OneSource2.lean`
  `pl2_one_source_adv` (no glue + at most one rod/redstone source => bounded advance),
  `PushReach.lean` (glue-free push reach, rays, never hits its side source), `RearSource.lean`
  (a powered rear piston has its source beside it), `MonoL6Count.lean` (counting core of the
  monotone L <= 6 theorem; monotone model only).
- Search tool `tools/pl2_ugame.py` (README). Model ("u-model"): every block +X exactly once per
  period, plus shuttle visits of observers and rods; every power option of sim.rs power_stage.
  Validated: at --pl 3 it rediscovers bank/pl3/compact_slime (plain, 2-/4-fold symmetric, and as
  periodic crystals), 20/20 real sim. PL2 results (ugame_runs/SUMMARY.md, `summarize.py`):
  * 0 closed designs in every run without injections: plain nmax 10 (3x3 rows) and nmax 9 (5x5
    rows, all options), L = 6..12; 4-fold symmetric quotients nmax 9 (~33-block machines; L = 6..8 all seeds,
    L = 9..11 only 7 seeds finished, 13 timed out); 2-fold symmetric quotients nmax 8; periodic crystals (period 3 and 4) nmax 8.
  * one injected pulse: 0 (nmax 9 plain; compact core + 1 pulse nmax 10, L = 6..9 complete).
  * one injected move: closures only at L = 6, all fail the snapshot check; the smallest is the
    inchworm [P, Q, O] + rod, killed by the tau-2 race (05:07, `min_extension.py`).
- Verified gadgets this session: `rod_relay_visit.py`, `min_extension.py`, and
  **`rodq_inchworm.py`** (20/20 same final state): an inchworm [P, Q] whose Q is held by an
  independent same-row rod retries its blocked extension, so the tau-2 race is gone. Added to the
  search as a source; with it (seed rodq) still 0 designs up to nmax 10 (grid 3, L = 6..12) and
  nmax 9 (grid 5, L = 6..12). Final tally (05:45): ugame_runs/SUMMARY.md, 245 runs, 231 complete,
  0 closed designs without injections; 3989 closures with one injected move, none pass the
  snapshot check.
- Best artifacts still from 12-07: `core7line.py` (1 pulse + 1 hop injected), `rear_visitor_y.py`,
  `rod_rear4.py`. Open lead: rod-held Q against the tau-2 race (05:11, with caveat).
- Reading: within the u-model, small PL2 machines are more than one source short; a PL2 flyer
  (if any) needs blocks that move more than once per period beyond observer/rod visits
  (pistons shuttled, slot blocks re-entering), as in Java PL1 machines.

## STATUS (22:30, updated 22:59, read first)
- Best artifacts: `core7line.py` (L = 7) = compact core {A, g2} + {g, Q} with its two sources in one
  pushed line [R1, O]; only V's pulse (tau = 1) and V's hop (+1 at tau 6) are injected. 20/20 x 6.
  `rear_visitor_y.py` (23:15): 7 blocks, NO teleports, A and Q self-fired through a -X visitor
  rear, 4 injected pulses per period (L = 12). 20/20 x 8. Start the 02:35 session here.
  `rod_rear.py` (23:25): same count (W, P_W, Y, Q injected), L = 9, rod = passive rear pulled
  once per period, A fired by arriving next to it; its A side scales to four cores.
  `rod_rear4.py` (23:29): four cores share that rod rear, 13 blocks, fully physical, 4 of 11
  fires per period internal, 7 injected (Q_1..4, Y, W, P_W). 20/20 x 8.
- Theory (all paper, sections from 21:35 on). The "structure theorems" hold ONLY in the
  monotone model (every block moves +X exactly once per period); the user pointed out that real
  PL2 flyers may move blocks sideways/backwards several times per period (Java PL1 does).
  Monotone results: links are trains; rods never ride with pistons; observers cannot feed slime
  relays (use glazed: slime-safe); u = L c - tau calculus; slime-free inchworm networks are
  impossible (every causal edge raises u). Conjecture: the monotone model has no PL2 flyer.
- Non-monotone tools verified in the real sim: `shuttle_back.py` (-X sticky shuttle sends two
  pulses BACKWARDS in u: the remedy for the forward drift), `rod_shuttle.py`, `relay_net.py`.
- The bottleneck in every design is +X transport (each helper block needs +1 per period, a +X
  action carries <= 2, core full, inchworm 1 free slot), not pulses (shuttles amplify, glazed
  relays fan out). Next: an engine with spare transport (a pusher whose front is refilled
  sideways, so it pushes twice per period), or core + train with -X shuttles powering Z, Y, V.
- Added 22:36-22:51 (read those sections): Lean counting core of the L <= 6 monotone theorem
  (`formal/Formal/PL2/MonoL6Count.lean`); u-sum lemma (any model) kills train + double shuttle;
  general causal-cycle frame (dx, dt) per step; ledger: with one-fire-per-piston designs,
  observers + shuttles are always exactly ONE pulse short, a relay firing >= 3 pistons in one
  tick closes it; rear lemma: a firing rear piston needs a source that visits the rear layer by
  a -X move (shuttle_back) or a second puller. sim.rs facts re-read: slime, honey, smooth stone
  and glazed are relay solids; a Rod hard-powers the solid it faces AND powers every adjacent
  piston (not through the piston's front), permanently.
- Added 22:51-22:59: Lean `rear_source_side` (real semantics); tau-2 race confirmed in the sim
  (`race_q2.py`, 8/20 vs 12/20); rear options 1 and 2 both cost extra pullers. Open lead:
  a LOCAL ledger for the rear neighbourhood (columns a..a+3). Note: a SIDEWAYS piston in the
  rear layer can be powered from column a+1 (only its front is excluded), so rear sideways
  shuttles are cheap to fire - unexplored.
- 23:06 `rear_visitor.py` (20/20 x 8): slime-free core [A, Q] with BOTH pistons fired from
  inside, rear A powered by a -X visitor (W/X shuttle). Injected: W x2, P_W, P_W's hop. First
  working non-monotone rear; closing it needs the u values 2L+2, 3L-4, 4L (see section).
## Working files
- `engine.py`: 5-piston, 9-block pack engine; with 4 injected pulses it reproduces itself +1 per
  period (20/20 seeds x phases). Open: supply the pulses from inside.
- `osc.py`: stationary PL2 self-firing shuttle (period 4): R pushes {g, W} out and pulls it back,
  W's home pulse hits T beside R. 20/20 identical traces. Shows the glued pack can re-fire its own
  pusher at PL2 (impossible at PL1).
- Other gadgets (all 20/20 unless noted): `core7.py`, `core7line.py` (compact core, outside
  sources), `rear7*.py`, `rear8rod.py`, `rear10*.py` (monotone rears), `g_release.py`,
  `rod_shuttle.py`, `relay_net.py`, `shuttle_back.py` (toolbox), `race_q2.py` (tau-2 race:
  8/20 vs 12/20, the negative control), `rear_visitor.py`, `rear_visitor_compact.py`,
  `rear_visitor_y.py` (non-monotone visitor rears; the last one has no teleports).

## Sim facts used (formal/Formal/Sim.lean)
- A powered observer powers the piston it faces directly (any piston not facing it), and
  hard-powers a solid it faces; the solid powers adjacent stationary pistons not facing it.
- angry is cleared every tick for unpowered pistons: no free delay.
- Moved observer fires 2 ticks after the move. Push moves at fire time t; sticky pull at t+2.

## Comoving pulse theory (06:30, paper)
Everything advances 1 per L. Comoving c = x - t/L. A pulse travels:
- pack (pull): puller fired at (x, t) -> pistons fired at x-1 (sides of g) or x-2 (rear face)
  at t+4: backward, dc = -4/3 or -7/3 (L = 12).
- push-moved observer: pusher at (x, t) -> observer at x+2 (or +3 in a line) fires at t+2;
  reaches pistons roughly x+1 .. x+5: forward.
Consequences:
- A cycle of packs whose pullers are fired by packs is impossible (each step goes forward in c by
  >= 4/3 when traced backwards): the 3-pack L = 12 ring (12 pistons, fan-out exactly 4) fails;
  its x-equations P_i / P_{i+1}' are inconsistent (sum 7 != 0).
- 2-pack L = 8 ring: the inchworm rear P is pulled at the same tick as the pack that fired it
  (order race) - dead.
- So any loop needs forward (push-observer) steps and backward (pack) steps balancing in c.
- Counting: sum over bodies of (#pistons - 1) = 0; links [Q, P'] are +1, every pistonless body
  (pack, pushed observer body) is -1. Eye link [Q, O] (inchworm whose front is an observer) is 0.

## 07:10 more theory (paper) and one gadget check
- `rs_arrive.py` (20/20 identical): a piston pulled next to a stationary redstone block at t fires
  at t+2 and stays extended while the block stays. Level power rule: a piston powered by a
  redstone block / rod / rod-powered solid fires 2 ticks after the later of the two arrivals and
  retracts 1 tick after the source moves; a powered blocked piston stays angry and retries, so
  arm races converge instead of failing.
- Where sources can live at PL2 (X-only, every piston productive once per period):
  redstone / rods next to a piston of their own body power it forever, so every level source is in
  a pistonless body (-1 in the balance). Observers can also sit in balanced pushed lines
  [O, P] (O fires P 2 ticks later) and [Q, O] (eye link; O cannot fire its own Q: arm race).
- Rear layer: rear blocks only move by pulls; a rear +X pusher's power source must be in the rear
  layer (side cell) or be a rear solid hard-powered from x+1. A rear body holding a piston and a
  source would need 3 blocks, so the rear source is a pulled pistonless body: the pack. The engine's
  E chain is the cheapest way to bring its puller back to x+2 (4-piston engine: puller ends >= x+3).
- No-glue unit rows [P, Q, X] (RESEARCH_LOG idea): an eye at a+3 fires P's at a+3 or more, so
  Z-firing chains strictly advance in x: impossible without a pack (stronger than the triangle
  argument there).
- Engine needs, as events: Q_r at (t=4, x=2) needs a pusher at (t=2, x<=0) or a puller at
  (t=0, x=3); the pack only gives (t=0, x=0). Re-timed engine with P' at 2 (E pulled before the D
  push): Q_Pi cannot both fire at 8 and be dragged by E at 10; and g' next to P' forces
  d+2 <= p+2 < d+2. Dead.
- Rod in the pack: P_r stays powered until the pack moves, too late for Q_r. Dead (again).

## 07:16 event reachability (paper)
Write a firing as an event (t, x). From a piston fired at (t, x):
- pusher -> pushed observer lands at x+2 -> fires pistons at x+1 .. x+5 at t+2, but a *pusher*
  fired that way is at x+2 or more (a solid's -X neighbour at x+1 faces the solid if it faces +X);
- puller -> pulled observer at x-1 -> pistons at x-3 .. x at t+4;
- level sources cannot fire a link's Q: Q's cell was P's until the push.
An inchworm Q at (Z+4, a+2) therefore needs a pusher at (Z+2, x <= a) or a puller at (Z, a+3).
For the rear inchworm, whose Z is fired by the pack at (0, a), neither exists unless something
else reaches back (a second pack firing at t=2, or a puller 3 ahead firing with Z).
Walker rear (glue pair {s1,B} pushed by A, {s2,A} pulled by B) avoids the arm race (B can fire at
+2), but at L = 6 the eye that fires B and the pack puller K and the pack that fires A and the eye
pusher Y need rows r0~r1, s_o~r0, s_o~c_g (or the s2-powered variant): triangles in the Y-Z grid.
Every variant tried needs more pistonless bodies than links. Next: pick a topology with two rear
events (two packs, t=0 and t=2 or 4) and solve its row embedding exactly, then real-sim it.

## 07:21 two-pack plan, why it still fails, and the parity idea (paper)
- Link Q's are the bottleneck: the only +1 bodies at PL2 are pushed lines [Q, P] (a 2-piston body
  cannot be pulled or glued), so every pistonless body costs an inchworm whose Q is hard to fire.
  Level power cannot fire a link Q (P sits in Q's cell first). A single pulse at Z+2 races Z's
  retraction.
- Rear pushers should be walker-type ({s2, A} pulled through glue by B): B can fire at +2 with no
  arm race. Rear pistons must not be next to their pack's glue when the pack is pulled unless they
  have moved or are extended (glue would drag them: 3 blocks).
- Two packs at L = 12 firing at 0 and 6, each pack's puller fired by the other side's eye at
  x = 2: walker rears fit (B at 2, pull at 4, pack pull at 10), but each side then has 2 pistonless
  bodies (pack, pushed eye) and the extra links need Q at Z+8, which pulls Z at the pack's pull
  tick (race). Dead as stated.
- Parity idea (untested): all pulses so far are at even ticks, and Q needs an event at Z+3 or a
  reach-back. A puller held by a level source retracts 1 tick after the source moves (odd), so its
  pulled observer fires at an odd tick: Q at Z+3 with no race. Costs one source body; worth a
  ledger.

## odd-parity rear (paper, the most promising lead so far)
Rear source = redstone block rho alone ({rho}, pulled by K in its own row). Rear pushers fire on
arrival (level power) and retract when rho moves. With rho moving at t_K = 1 (K pulls at 1):
- Z (link rear) pulled to a at -2, powered at 0, pushes [Q, P] at 0; rho moving at 2 ->
  Z retracts at 2 (arm gone at 2).
- Y' (rear eye pusher) pulled at -1 (odd), powered at stage 1 (rho still there at stage start),
  pushes [O, P_Y] at 1; O lands at a+2 and fires at 3: Q at 3, no race.
- Q pulls Z at 5; rho is at a+1 since 1; Z fires at 7: **L = 7**, no order races in the rear.
- K (pulls rho at 1) and Y''s puller (pulls at -1) need events at 6 and 4, or level power.
Obstacles: Z and Y' both touch rho (rows r~c, s~c), O must touch Q (s~r): a triangle. A square
r-c-s-t works if a solid T sits at (a+2, t) at tick 3 (one more body). Pullers of rear blocks sit
at a+2 and cannot be pushed in their own row (their head needs a+1), so they ride on rear pushers
walker-style ({sigma, K} pushed by a rear pusher). Next session: ledger + row embedding for this
rear, then a real-sim gadget of the L = 7 rear with the forward pistons injected.

## 07:31 MILESTONE: odd-parity rear in the real sim (`rear7.py`)
L = 7 rear exactly as above (rows r=(2,1) c=(3,1) s=(3,2) t=(2,2) u=(3,3), T = smooth stone),
with K fired at tau=6, W at 4 and K, W, T moved +1 by hand: **20/20 seeds x phases, 4 periods,
state = start shifted +1 each period.** Confirms: Y' fires at stage 1 although rho moves in that
stage (power snapshot), Q fires at Z+3 with no race, level power gives Z at 0/7, Y' at 1/8.
Forward machine still owed (times mod 7, rear at a):
- fire K at 6 (K at (a+3,c)); fire W at 4 (W at (a+2,u));
- move K +1 in [2,4]; move W +1 in [0,3]; move T +1 in [4,9] (T used only at 3);
- P (a+3,r) from 0 must fire in [0,4]; P_Y (a+3,s) from 1 must fire in [3,5].
Ledger now: link [Q,P] +1, rho -1, T -1: one more link needed, or T must join a body
(T cannot be glue: it touches O; glazed cannot be glued or pulled).

## 07:38 rod-square rear: T gone, ledger balanced (`rear7rod.py`, 20/20 x 4 periods)
Replace rho by a rod facing +Z (rods soft-power every adjacent piston and hard-power the faced
solid). Rows form a square r-c-u-s: r=(2,1) Z,Q,P; c=(3,1) rod,K; u=(3,2) g_Y,W; s=(2,2) Y',O,P_Y.
The rod powers Z directly and Y' through g_Y (hard-powered); O (a+2,s) faces Q (a+2,r) directly
(s~r), so no relay solid. Glue check: g_Y moves at 6, when the rod has already left (a,c).
W must leave (a+1,u) by tau=1 (the rod lands at (a+1,c), c~u, and would fire it).
General timing: rod moves at m, L = m+6, Y' fires at m, Q at m+2, Z at 0 (retracts m+1).
Ledger: [Q,P] +1, {rod} -1, every other body 1 piston. Movers: Z->[Q,P], Q->Z, K->rod,
Y'->[O,P_Y], W->{g_Y,Y'}; spare P (fire in [2,4]), P_Y (fire in [3,5]) for the bodies K, W.
Still external: pulses K@6, W@4, P, P_Y; moves K +1 in [2,4] (puller M at (a+4,c) riding
{sigma(a+4,r), M} pushed by P works geometrically: f_M in {0,1}, f_P in {3,4}); W +1 exactly
at tau 0/1 (puller N at (a+3,u), fires 6 like K, moves +1 in [2,4] like K - nothing carries it
yet). Pulse supply is the real gap: the only free pulses are moved observers, and every spare
body slot is full. Next: twin rears (A, B shifted in x and t, rows rotated) where each one's
P/P_Y lines carry the other's pullers and observers - write the row/time table first.

## 07:39 forward constraint table for the rod-square rear (paper; tau mod 7, rear at a)
Sim timing used: a piston moved at t is moving in the snapshot of t+1 and can fire at t+2; a rod
moved at t powers from t+2. So W may hop (a+1,u)->(a+2,u) at tau 0, 1 or 2 (at 2 it is still
moving when the rod settles at (a+1,c)).
| piece | where | fire | moved | constraint |
| K  | (a+2,c) -> (a+3,c) | 6 | +1 in [2,4] | must be state 0 when pulled; mover M at (a+4,c) |
| M  | (a+4,c), rides {sigma (a+4,r), M} | 0 or 1 | by P at 3 or 4 | P pushes after M finishes |
| W  | (a+1,u) -> (a+2,u) | 4 | +1 at 0..2 | puller N at (a+3,u) fires at 5..0 |
| N  | (a+3,u) -> (a+4,u) | 5, 6 or 0 | +1 after its pull, before next fire | no carrier found |
| P  | (a+3,r) | 3 or 4 | by Z at 0 | carries {sigma, M} |
| P_Y| (a+3,s) | 3..5 | by Y' at 1 | free: should carry N's mover |
Open: (1) pulses for K@6, N, M, P, P_Y, W@4 - only moved observers give pulses and every body
slot is taken, so pulses must come from observer-carrying bodies that a link pays for;
(2) N's carrier (P_Y's line is at a+4, N sits at a+3). A second rear copy B (shifted in x and t,
rows rotated) whose O/P/P_Y lines reach A's pieces, and vice versa, is the next thing to tabulate.

## 07:42 pulse economy (paper) - why the forward part is the hard part
- `rear7rod.py` also passes 10 periods, 20/20.
- Firing sources at PL2: (i) level sources (rod / redstone): a source body is -1; pistons next to
  it fire at their own arrival + 2 but all retract at (source move + 1); (ii) moved observers: one
  pulse per period, into one piston or one solid (relay to all pistons touching it). Observers sit
  in eye lines [O, P'] (0) or pistonless bodies (-1).
- A moving non-glue block never drags glue, so 1-block bodies ({Z}, {K}, {W}, {rod}) cannot take
  a passenger unless the puller grabs a glue block instead.
- Rod-square rear needs, per period: K pulse at 6 (or a level source leaving at 0 - only Q and P
  move at 0, and a source in P's cell would power Q through its back), W pulse at 4, M at 0/1,
  P at 3/4, P_Y at 3..5. The rear's own observer O is spent on Q. The rear rod reaches only
  x <= a+2, while the forward pullers sit at a+3, a+4.
- So the forward part needs its own pulse sources: at least one more observer line or level source,
  and each extra pistonless body needs another link. Next session: enumerate forward gadgets on
  the pinned rear (small fixed layout: rows r, c, u, s plus their outer neighbours, x in a+2..a+6,
  pieces from {slime, observer, rod, piston}) - a gap-fill check, not a blind search - with the
  constraint table above; or prove the pulse ledger cannot close.
- Loophole to check next: the balance law assumed every body moves once per period in X. A
  sideways sticky shuttle (osc.py: R pushes {g, W} out and pulls it back) moves its body twice per
  period and gives two observer pulses (out + back) per period for one piston, at the cost of
  carrying the shuttle in X. Pulses, not X-moves, are the scarce resource in the forward part, so
  a carried shuttle clock may be the right forward gadget.

## 07:46 in-tick races kill "P carries K's puller M" (paper, from sim.rs tick order)
sim.rs processes "finish retraction" (state 3 -> 0) in the piston's own random turn, so a piston
that starts retracting at t is only safely movable at t+2. With that:
- P must be state 0 by Z's push at L: f_P + 2 (retract) + 1 (finish) <= L-1, so f_P <= L-4
  (m=1: P in [2,3]; m=2: P in [2,4]).
- K (pulls the rod at m) is movable from m+2; it must fire at L+m-2 from a+3, so its hop is in
  [m+2, L+m-4]. M fires at hop-2, is movable from hop+2, so P would push {sigma, M} at
  >= m+4 > L-4. Contradiction for every m: P cannot carry K's puller. P_Y (row s) cannot glue
  to row c. So K must be hopped by something else (a rod-level pusher at (a+1, c-side) is
  extended until the rod leaves, so it cannot be re-armed either).
The teleport-based `rear*rod.py` checks do not see these races: next check must replace teleports
by real movers one at a time.

## 07:50 timing algebra for the rod-square rear, general m (paper)
L = m+6. Rear moves: 0 (Q,P pushed), m (rod, O, P_Y; Y' fires), m+4 (Z pulled), m-2 (g_Y, Y'
pulled; K fires), W fires m-4. Safe windows (in-tick finish rule): P fires in [2, m+2],
P_Y in [m+2, 2m+2], K hop in [m+2, 2m+2], W hop in {m, m+1}.
- Release mechanism (new): a puller held by a level source S retracts 1 tick after S is pushed
  away, so "fire K" can be replaced by "push K's source at m-1", "fire W" by "push W's source at
  m-3". With m >= 3, m-1 lies in P's window (m = 3, L = 9: P at 2), but P's line sits at
  a+4..a+5 and K at a+2: not adjacent. Same distance problem as before.
- Pulses from moved observers: K's pulse needs a move at 2m+2, W's at 2m (mod L); the rear
  moves at {0, m, m+4, 2m+4}: m = 4 (L = 10) puts both on rear moves (Z's pull at 8 = 2m,
  Q/P's push at 0 = 2m+2), but those bodies ({Z}, [Q,P]) have no room for an observer.

## 07:51 why K and W cannot use the rear rod, and a forward-rod sketch (paper)
- K (pulls the rod) and W (pulls g_Y) both have the rod-powered block at their *front* (rod at
  (a+1,c) is K's front after the pull; g_Y is W's front), and a piston is never powered from its
  front. So neither can be rod-level; both need forward power.
- Forward rod R2 in P's line [R2, X] at (a+4, r): M at (a+4, c) is R2-level, retracts at f_P+1,
  pulling K at f_P+1; window needs f_P in [m+1, m+2] (nonempty). Open: who carries M (+1 per
  period), and R2's body is pistonless (-1) unless X is a piston (then [R2, X] is 0 and X is a
  further spare pusher at a+5).
- So a candidate forward: P pushes [R2, X]; R2 holds M (K's hop) and maybe P_Y-side pieces; X
  pushes M's carrier... Each step moves the problem one cell forward; the front-most pieces
  must be moved by pushes only (front layer), so the chain must end in a body pushed by a
  piston that something behind fires. Not closed.

## 07:52 glued release block G (paper, promising piece)
Put a slime G glued to K's side, body {G, K} (0 in the ledger), e.g. G at (a+2,(4,1)) next to
K at (a+2,c). A forward rod R2 faces G (e.g. from (a+2,(5,1)), facing -Y). Then K is held while
R2 faces G and retracts (pulls the rear rod) 1 tick after R2 leaves: R2 must move at m-1.
{G, K} hops later (K movable from m+2); R2's +1 move puts it facing G's new cell, so K re-arms
on arrival (+2) and is held until R2 moves again at m-1+L. No pulse is needed for K at all.
G (a solid) also powers every other piston touching it, so one R2 departure can release several
pullers at once (same retract tick). Cost: R2's body (pistonless unless in a line with a piston)
and its mover at m-1 (m >= 3 puts m-1 in P's window, but P's line is in row r).
Open: carriers for {G,K} (pull K from (a+4,c)) and for R2. Same trick for W would need a source
leaving at m-3.

## 07:54 m = 4 (L = 10): K fired for free by an eye link (paper)
With m = 4, K fires at m-2 = 2 = 0+2: replace P by an observer O_P (link [Q, O_P], pushed by Z
at 0, O_P fires at 2) facing +Y into a slime G at (a+3,c) glued to K's back: body {G, K}. G
relays the pulse, K fires at 2 and pulls the rod at 4 = m. {G,K} hops in [6,10] (pull G from
(a+5,c)). Costs: the link becomes an eye link (0 instead of +1), so the ledger is -1 (rod) and
needs another link; P (spare pusher) is gone. W still needs a pulse at 0 (an observer moved at
8: only Z moves then) and a hop at 4/5. Coincidences for L = 7 (m = 1): K's release tick 0 =
Q/P push, W's release tick 5 = Z pull - but those bodies carry no source.

## 07:56 more forward notes (paper)
- Level-held Q (instead of O's pulse) would make Q's arm race harmless (angry retries), but every
  level source for Q also powers P before the push or keeps Q extended through Z's push: the pack
  {rod, G} variant fails because G sits next to Q for a whole period (Q immovable at Z's push).
- A rod moved twice per period (sideways shuttle) gives two release times from one source.
  Checked for K (release m) + W (release m-2): the windows do not fit (K needs >= 3 ticks of
  power before m, W needs the shuttle's other departure at m-3).
- W's neighbourhood at its fire tick m-4 (W at (a+1,u)): (a+1,c) free until K fires at m-2,
  (a+2,u) (W's back) free until W hops, side cells (a+1,(4,2)), (a+1,(3,3)) free; O sits at
  (a+1,s) but faces Q. A pulse there needs an observer moved at m-6 = 0 (mod L), the tick of Z's
  push: no observer moves then unless the link becomes an eye link (m = 4 variant uses that
  for K). With L = m+6 the eye link's pulse lands at 2, which is W's fire tick iff m = 6.

## 07:57 gadget: glued release block works (`g_release.py`, 20/20 identical)
K held through slime G by rod R2: K extends at 0; R2 pushed away at 5 -> K retracts at 6 and pulls
T; M pulls G at 10 dragging K ({G,K} hop, PL2 load 2); R2 faces G again -> K re-extends at 12
with no pulse. So a puller's pull tick = (its source's move) + 1, and re-arming after a hop is
automatic. This removes K's pulse; what remains for K is a mover for {G,K} and a mover for R2
at m-1.

## 08:01 toolbox, verified (20/20 per-tick action sets identical)
- `g_release.py`: glued release block (above).
- `rod_shuttle.py`: rod R shuttled sideways by a pulsed sticky S at s (out) and s+2 (back).
  A piston touching R's *out* cell fires at s+2 and retracts at s+4 (a pulse from a rod: R is
  present in exactly one snapshot there); a piston touching R's *home* cell is released at s+1
  and re-armed at s+4. One pulse into S thus gives: a release at s+1, an extension at s+2, a
  second release at s+4 (the out-cell piston) and a re-arm at s+4.
Timing rules used everywhere: pushers fire at (arrival of piston or source) + 2; held pistons
retract at (source departure) + 1; observers pulse at move + 2; a moved block is movable again
at its piston's retract + 2.

## 08:04 eye-link rear, K pulse-free (`rear10eye.py`, 20/20 x 6 periods)
m = 4, L = 10: link [Q, O_P]; O_P (pushed by Z at 0) pulses at 2 into slime G glued to K's back;
K fires at 2 and pulls the rod at 4. Injected now: only W's pulse (tau 0) and the hops of {K,G}
(before 7) and W (before 5). Price: the ledger is one link short (eye link 0, rod -1), so the
forward part must contain one more link than pistonless bodies.
Remaining needs at m = 4 (rear at a): W pulse at 0 at (a+1,u) (or a release at 1);
{K,G} hop in [6,10] ((a+2,c),(a+3,c) -> +1; pull G from (a+5,c), or push K... rod behind);
W hop at 4/5 ((a+1,u) -> (a+2,u)). Spare pusher: P_Y at (a+3,s) from 4, fire in [6,10].

## 08:06 one pulse, two pullers (paper, next to check)
In `rear10eye.py`, G at (a+3,c) also touches (a+3,u). A sticky -X puller N there fires with K at
2 (O_P -> G) and retracts at 4, pulling W from (a+1,u) to (a+2,u): exactly W's hop window, and W
is movable at 4 (its pull was at 2). So W's hop needs no pulse either. N must hop +1 in [6,10]
(same window as {K,G}).
Left for m = 4: W's pulse at 0 (or a release at 1); hops of {K,G} and N in [6,10]; one extra
link. Idea for N's hop: P_Y (at (a+3,s) from 4, fire window [6,10]) pushing [O_X, Y] at 6;
O_X lands at (a+5,s) facing (a+5,u) and fires a puller N2 there at 8, which pulls N at 10. P_Y
itself then needs a trigger at 6 (O's pulse at 6 is spent on Q).

## 08:07 verified: one pulse fires K and N (`rear10n.py`, 20/20 x 6 periods)
N at (a+3,u) fires with K at 2 through G and pulls W at 4. Injected now: W's pulse at 0 and the
hops of {K,G} and N (both +1 before 7). Hop order constraint (paper): G touches both K and N, so
G may only move when N has already left (N is not glue, so N's own hop does not drag G): N hops
first (puller N2 at (a+5,u), fire in [4,7]), then {K,G} (puller M at (a+5,c) grabbing G, fire in
[5,8]). M and N2 sit in adjacent rows at the same x, so no single relay solid touches both
(no triangles), and P_Y's line cannot reach them without a third block.

## 08:11 dead ends checked on paper (so the next session does not redo them)
- W's trigger: W fires at m-4 at x = a+1; pulses there need an observer moved at m-6 = m+4 (mod L
  only for m = 4, Z's pull, and {Z} cannot carry an observer) or a source leaving at m-3 (no rear
  move then). Level-holding W by the rear rod (W left at (a+1,u)) makes it retract at m+1.
  Swapping K/W roles or one puller doing both: no.
- "Two-row rear" (rod behind Z at Z's back, Y' one cell behind with its own link [Q_Y, O]):
  removes W and g_Y and balances with one spare, but the rod can only step into Z's old cell after
  Q has pulled Z away, so Z fires on the rod's arrival and is held until the rod's next departure:
  Z is extended when Q must pull it (z = d + 4 lies inside Z's hold [d+2, d+L+1]). Dead.
- Rod behind Y' / relays for Z or Y' through extra solids: every variant needs either a row
  triangle or a pistonless relay body.

## 08:12 pulse routing (paper): why W is the bottleneck
Stages: a push stage moves a pulse forward (pusher at x fires at t -> its pushed observer pulses at
t+2 into cells around x+2..x+3); a pull stage moves it back (puller at x fires at t -> pulled
observer lands at x-1 at t+2 and pulses at t+4). Eye lines [O, piston] make push stages free in
the ledger; pulled observers cost -1 each.
From the only spare pulse (O_P's relay at (a+3, t=2)) to W ((a+2,u) at t=10 in the next
period's frame) needs dx = -1, dt = +8: two pull stages (two pistonless observers, two more
links) - or a second eye link whose pulse lands at 0 near x = a+1, which needs an observer moved
at 8 (only Z moves then). Pull-only O (O pulled into (a+2,s) by a puller at (a+3,s) instead of
pushed by Y') would remove Y', g_Y and W, but costs -1 (O alone) and needs that puller fired at
m-2 like K, with no shared relay cell (row triangle).

## 08:13 candidate architecture B (paper, coherent but not closed)
Drop Y', g_Y, W: O is *pulled* into (a+2,s) at m by PO (sticky -X at (a+3,s)); O pulses Q at m+2.
K (a+2,c) pulls the rear rod at m. Both pullers must release at m, so hold both with one forward
rod R_F departing at m-1: rows square r-c-c'-s; R_F at (a+2,c') soft-powers K (side) and faces +X
into slime G_PO at (a+3,c') glued to R_F, which powers PO (side). Body {R_F, G_PO} moves +1 at
m-1; afterwards R_F touches K's hop cell (a+3,c) and G_PO touches PO's hop cell (a+4,s), so both
re-arm on arrival. Pieces: Z, Q, P (r); rod, K (c); R_F, G_PO (c'); O, PO (s).
Ledger: [Q,P] +1, rod -1, {O} -1, {R_F,G_PO} -1: two links short. Open: mover of {R_F, G_PO} at
m-1 (pull G_PO from (a+5,c')), hops of K and PO, P's use.

## 08:15 more paper on architecture B and links
- {R_F, G_PO} can be a pushed *line* [R_F, G_PO] with G_PO glazed (solid, never glued): pushed by
  V at (a+1,c') at m-1. V's trigger at m-1 is again the missing event (the rear rod reaches
  (a+1,c') only from m). With an eye link (O_P pulses at 2): m = 3 makes 2 = m-1, but O_P sits at
  (a+3,r), two cells from V. m = 5 makes O_P's pulse the trigger of a puller of G_PO, again out of
  reach.
- Level-held link pullers: a link [Q', P'] can be level-held only if its source arrives in the
  same tick as the push (otherwise it fires P' first); its release then needs the source to leave
  mid-period, i.e. a second move of the source.
- Two rear rods offset by one tick (rod2 releasing rod1's puller) need rod2's puller released one
  tick earlier still: a chain that only closes with L rods.
Summary: every rod-based rear found needs at least one trigger at m-1 or m-2 (K) and the rear
itself only produces events at 0, m, m+1, m+2, m+4 (and an eye link adds 2). The forward part
must create an independent event stream; the toolbox (eye lines, glued release blocks, rod
shuttles) can route it, but every route found so far costs pistonless bodies faster than links
pay for them.

## 08:42 compact core at PL2 with outside sources (`core7.py`, `core7line.py`, both 20/20 x 6)
compact_slime (bank/pl3) is exactly the core {A (+X), g2} + {g, Q (-X sticky)} plus an observer on
each slime. At PL2 the observers must leave the bodies, and anything adjacent to a slime when it
moves is dragged, so sources must touch the pistons without touching g or g2 at their move ticks.
Timing (A fires 0, pushes {g, Q}; Q fires L-4, pulls {g2, A} at L-2):
- A held by a rod R1 (touching A, or facing g2): R1 moves +1 once per period at v1 in [0, L-5]
  (A fires on arrival + 2, retracts at v1 + 1 + L... movable before the pull).
- Q fired by an observer O moved at L-6 (pulse at L-4).
- With v1 = L-6 both sources move together: R1 facing g2 and O facing Q from the same row s''
  next to s form a pushed line [R1, O]; V (+X plain) behind R1 pushes it. R1 never touches Q
  (it enters each cell one tick after Q left the neighbouring one) and leaves g2's side before
  g2 is pulled. V must not reach g2's old side cell before the pull (V hops at >= L-2).
Core + train (paper): row s'' = Z, Y, V, R1, O (rear to front). V pushes [R1, O] at v = L-6;
Z pushes [Y, V] at z in [L-1, 2L-8] (V's hop); Y (-X sticky) pulls Z at z + L - 2.
Bodies {A,g2} {g,Q} [R1,O] [Y,V] {Z}: 5 pistons, 5 bodies, ledger 0, 9 blocks.
Holds (mod L): V by any rod leaving in [v, z-3]; Z by a rod leaving in [z, z+L-5] (in-phase rods,
which leave at v, fit both when z >= L-1); Y needs a release at z+L-2 (source leaving at z+L-3)
or a pulse at z+L-4. For L = 9, z = 9: Y's pulse time equals Q's (5) but O cannot reach Y (4 cells
apart); a source leaving at 6 = a machine of phase +3. A slime g2' of such a machine is only
hard-powered for snapshots [L+phi, v+L+phi], which avoids holding V by mistake (a rod sitting a
whole period next to Y's new cell would also hold V there before V leaves).
Plan: a ring of phase-shifted machines (phases 0, 3, 6 at L = 9), each machine's Y held by the next
machine's g2 relay, V and Z by rods; slime-adjacency hazards must be checked cell by cell.

## 09:00 paper: why core + train arrays cannot close, and the mover-cycle law
Train servers (L general, v = L-6, train Z, [Y, V] behind the line [R1, O]):
- Own sources (R1 at the front of row s'', g2 relay in row s) never touch the own train, and both
  release at v+1, while Z and Y need releases at least 3 apart.
- A source of machine j (phase phi) releases at v+phi+1; a rod sits a whole period at one cell,
  a g2 relay is powered only for snapshots [phi, v+phi] (relative). Requirements per machine:
  V fires exactly at v (rod: needs z = 2L-8), Z release in [z+1, y_p-2], Y release at y_p, and a
  rod next to Y's new cell would also fire V before V leaves (use a relay for Y).
- Comoving offsets of the servers (machine anchor c = a - phi/L): Z's server sits about 4 cells
  behind, Y's 2.5 behind, V's 1-1.5 behind the served machine. Every server is behind, so the
  rearmost machine of any finite array has no server: **dead** (trains sit behind their own
  sources). Same for chains of inchworm machines (each spare P only reaches lines 3 cells ahead).
Mover-cycle law (general, exact for "every body moves +1 once per period"): follow p1 -> body(p2)
-> ... where p_i moves the body holding p_{i+1}; offsets off = (mover x) - (moved piston x) at the
move: push of a glued pair or single -1, push of a line [X, p] -2, pull of a glued pair or single
+2, pull of an in-row pair [p, g] +3. Then sum(off) = number of i with T_i < T_{i+1} (cyclic
ascents of the move times), which lies in [1, k-1]. Core (-1, +2): 1. Inchworm (-1, +2): 1.
3-cycles: only (-1, -1, +3); a line push is always followed by a push (the line's piston faces
+X), so (-2, +2, +2) is impossible. 5-cycle found on a 2x2 row square: [O, p2] line, three glued
pullers {g3,p3} {g4,p4} {g5,p5}, {g1,p1}: offsets (-2, -1, +2, +2, +2), 10 blocks, 1 observer;
it closes geometrically, but g4 (row next to r) always sits beside O or p2 when it moves
(collected -> 3 blocks) unless p2 is held extended; and 1 observer for 5 pistons.
Takeaway: observers only live in eye lines [O, p] (before pushers) inside cycles; pullers need
glue; a closed design needs cycles with several eye lines and slime fan-out.

## 21:35 structure theorems for the MONOTONE model only (paper)
**Scope (corrected 22:00 after the user's objection): these hold only in the self-imposed model
"every block moves only in +X, exactly once per period" (the 03:27 restriction). They are FALSE
for PL2 flyers in general: blocks may move sideways or backwards and several times per period,
pistons may fire several times per period, and blocks may enter a front cell sideways (Java PL1
flyers work that way; our own rod_shuttle gadget already breaks claim 1).**
Setting: every block moves +1 once per period; a "body" = the set moved together. Facts from
sim.rs (re-read): a retracting arm is removed at retraction start; angry is cleared for every
unpowered non-moving piston each tick, so a pulsed piston whose extension fails never retries.
1. One move per piston per period. A +X piston can only push (its retraction pulls back what it
   pushed, or nothing); a -X sticky piston only pulls. Two pushes by one piston would need a
   second body in its front cell, which can only enter from behind (the piston's own cell).
   So #pistons = #bodies (ledger 0).
2. Links are trains. A body with 2 pistons and no glue is an in-row line [p1, p2] pushed by p0
   directly behind. p1's front is p0's arm cell, so p1 is a -X puller of p0 (else dummy or a
   double move of p2); p2 faces +X. p0's body is {p0} (Y pulls p0, a non-glue block). So every
   link is exactly the train Z, [Y, V].
3. Rods and redstone blocks never ride with a piston: in a 2-block body they are adjacent to
   the piston, which is then always powered and never retracts (immovable when extended).
   So every rod lives in a pistonless body and costs one train.
4. Observers never power a slime relay: the slime must be adjacent to the (stationary,
   movable) observer at the slime's own move tick (relative positions only change at the two
   move ticks), so the slime collects it (3 blocks -> the move fails) or, when both move in the
   same tick, the result depends on order. Fan-out from an observer needs a non-sticky relay
   (stone, glazed) that occupies a body slot of its own.
5. Train-free (all-observer) machines: observer bodies are pushed lines ([O, P+] eye line, or
   [Q, O] cargo on an inchworm), so an observer moves at a fire time m and fires at m+2. The
   set F of fire times is closed under -2: |F| >= L/2 (L even) or L (odd), and each class needs
   its own observer body. Inchworms need Y >= push+3 (arm race at push+2), so L >= 8 for them.
6. L = 6 is rigid: push = fire = move+2, pull = move+4. For every mover cycle with e2 pushes of
   lines with the piston second (-2), e1 other pushes (-1), v2 glued/single pulls (+2), v3
   in-row pulls [Q, g] (+3): **5 v2 + 8 v3 = 8 e2 + 5 e1** (from sum(off) = #ascents =
   (2 #push + #pull)/3). Smallest cycle with an eye line: E -> pushed {g, Q1} -> Q1 pulls
   [Q2, g'] -> Q2 pulls {g'', P3} -> P3 pushes E (times c, c+2, c, c+4). Three shifted copies give
   the 3 needed observers but 4 pistons per pulse and no free slot for a non-sticky relay.
Consequence: a PL2 flyer is either train-based (rods; each rod body needs Z, Y, V and their
sources) or an all-observer machine with >= 3 observer lines plus relay lines, and the extra
-2 pushes must be paid by in-row pulls. Next: size the smallest L = 6 or L = 8 all-observer
design with relay lines [S, P+], or turn 1-6 into an impossibility argument.

## 22:08 slime-free inchworm networks (paper, new family; monotone but hazard-free)
Unit: in-row inchworm Z (+X plain), Y (-X sticky), cargo c: Z pushes [Y, c] at phi (pulse), Y fires
at phi+q (q >= 3: Z's arm is removed at phi+2, a pulsed Y that fails never retries), pulls Z at
phi+q+2, Z re-fires at phi+L (L >= q+4). No slime anywhere, so no glue hazards at all.
Cargo = observer O (pulse at phi+2, facing sideways into a relay, or +X into the Z of the machine
ahead) or a non-sticky relay S (stone): S sits at Y's back, so a pulse into S fires Y and every
other piston touching S (the Z of the machine directly ahead in the row, side pistons).
Facts:
- Fire-time closure: a pulse at t comes from an O moved at t-2 = its machine's Z fire time, so the
  fire set is a whole parity class (L/2 times for even L, q even), one O-machine per phase.
- Fan-out count: o observer machines, s relay machines, relay fan-out f: f - 3 >= o/s needed
  ((f-3) s >= o), so relays must fire >= 4 pistons (own Y + front Z + 2 side pistons).
- In-row stacking (relay or O of machine i touching the Z of machine i+1 ahead): the Z ahead must
  leave before machine i pushes again: L >= 2q + 4 (q = 4, L = 12 is the first case).
- Corner obstruction: rows are cells of the (y, z) grid; any finite set of rows has a row with at
  most 2 side-neighbour rows (minimal y, then minimal z). One-phase-per-row layouts need 3 side
  rows per row (phases rho +- q and rho - 2): impossible. Layouts with several machines per row
  must give the corner rows their feeds in-row.
- Extra firings are harmless only while the piston's front is blocked (Z while Y's arm is out,
  Y while Z's arm is out); a Y fired before the push shoves Z backwards.
Open: a finite layout with rich rows (several machines per row) for L = 12, q = 4.
Gadget `relay_net.py` (20/20 identical): O-machine's observer pulses a stone relay sitting at an
S-machine's Y back; that Y and the Z of the machine ahead in the row both fire at 4, pull at 6.

## 22:15 comoving offset calculus; slime-free inchworm networks are IMPOSSIBLE (paper)
For a periodic family of events (fire of a piston, pulse of an observer) at column c and time tau,
set u = L c - tau. Two periodic events coincide iff they have equal u (u mod L fixes tau mod L).
Inchworm with Z-fire u = z and Y delay q (4 <= q <= L-4, even here):
  Y fire  z + 2L - q;  cargo observer pulse  z + 3L - 2;  cargo relay event  z + 3L - q;
  Z of the machine ahead fired by our relay  z + 4L - q;  by our observer facing +X  z + 4L - 2.
Lateral contact = equal u. Every causal edge raises z:
  relay -> Z target: z' = z + 3L - q >= z + 2L + 4;  relay -> Y target: z' = z + L - q + q' >= z + 8;
  O pulse -> relay feed: z_S = z_O - 2 + q_S >= z_O + 2;  O -> Z / Y direct, in-row fronts: larger.
So the machine with the smallest z has no source for its Z: **no finite slime-free inchworm
network exists** (any L, any q). This is the 03:27 "drift" in exact form: pushed cargo sits ahead
of its pusher, so every pulse it gives lands further forward in u.
Where backward edges can come from: (a) slime bodies (the core: Q ahead pulls A behind; PL3
compact_slime closes this way with glued observers); (b) non-monotone moves: an observer
shuttled sideways at the column of its shuttle S pulses at u_S - 2 (out) and u_S - 4 (back),
i.e. backwards in u. Conjecture: the monotone PL2 model has no flyer at all (a potential
argument over bodies); a PL2 flyer then needs sideways/backward moves, like Java PL1 machines.

## 22:20 backward pulses and the slot economy (paper)
u-shifts of the elementary sources (u = L c - tau; a piston firing at u_p):
- +X push of cargo: the cargo's pulse lands at u_p + 2L - 2 or more (forward).
- pull of a glued pack / a level-held pulled piston: about u_p - (L + 4) (backward), but at PL2
  the pulled body is {slime, X}: X = observer or rod makes it pistonless (a train is needed).
- sideways shuttle (sticky, out and back): u_p - 2 and u_p - 4.
- **-X sticky shuttle** (sticky piston facing -X with an observer in front: pushed back 1, pulled
  forward 1): pulses at u_p - 2L - 2 and u_p - L - 4. Strongly backward, two pulses per firing.
  This is the cheap way to send power backwards once moves need not be monotone.
Slot economy in the monotone model: a 2-piston mover cycle is a core (0 free slots) or an inchworm
(1 slot: the cargo); rods cannot sit in a slot next to a piston; so every cycle needs 2 fires but
offers <= 1 source slot. Fan-out relays make the count feasible ((f-3) s >= o), but the u
argument kills slime-free networks and cores need rods (trains) for their backward edge.
Plan: core + a -X sticky shuttle that turns one core event into V's pulse ~2L behind; the shuttle
and its observer still need their +1 per period (look for a design where the core's own pull
or push gives it).
Gadget `shuttle_back.py` (20/20 identical): W (-X sticky) pushes observer X back at 0 and pulls it
home at 2; X fires the piston beside its back cell at 2 and the one beside its home cell at 4.

## 22:24 synchronised designs and the transport bottleneck (paper)
- L = 6 fits exactly one -X shuttle W to the core: W fires at 4 (with Q's pull), X's back pulse
  at 0 fires A, X's home pulse at 2 fires Q. But W needs its own pulse at 4 and W, X need +1.
- "SYNC6" (all pushers fire at 0, all pullers at 2, L = 6): pullers' pulses come from observers
  pushed at 0, pushers' pulses must come from observers moved at 4 = pulled packs (pistonless ->
  trains, impossible at L = 6 because a train's Y races Z's arm). Monotone SYNC6 is dead.
  Non-monotone fix: an observer pushed +X at 0 (pulse 2) that a sideways sticky shuttle S (fired
  at 2 with the pullers) moves out at 2 (pulse 4, aim it at nothing) and back at 4 (pulse 0):
  three pulses per period from one observer.
- The real bottleneck is +X transport, not pulses: every block needs +1 per period, a +X action
  carries <= 2 blocks, the core is full (4 blocks / 2 actions), an inchworm has 1 free slot, and
  every helper piston (shuttles, relays' movers) adds a block to carry. Pulses can be amplified
  (shuttles: 2-3 per observer; glazed relays: fan-out up to 5, glazed is slime-safe), transport
  cannot, unless a piston pushes twice per period (its front refilled sideways), which itself
  needs sideways shuttles.

## 22:28 more paper: monotone fan-out geometry, slime inchworm
- Monotone, observers only (no rods): every observer is moved by a PUSH (pulled bodies on mover
  cycles are {g, p} or {p}; pistonless bodies are pushed by a train's V). A pushed observer lands
  >= 1 column ahead of its pusher, the cell behind it is the pusher's arm at the pulse snapshot,
  so a pulse (direct or through one relay) lands at u >= u_pusher - 2. Not an immediate
  contradiction (cycles may use -2 steps), so the monotone conjecture stays open.
- Monotone L = 6 eye-line/relay family: switches push->pull need glued bodies {g, Q} / {g, P};
  balance 5 v2 + 8 v3 = 8 e2 + 5 e1 gives v3 = e2; fan-out needs 2y >= x + 2s (x eye lines,
  y relay lines, s switches) -> smallest count x = y = 3, s = 1: 14 pistons, 28 blocks. A finite
  check of this family is possible but is a search; not started.
- Slime inchworm (non-monotone, 3 blocks): P (+X), g (slime), W (-X sticky) in a row. P pushes
  [g, W] +1; W pushes g back -1 (alone: P is not next to g then); W pulls g +1 and g collects P
  (now adjacent) -> P +1. Net +1 for all three, g moves 3 times. No free slot (an observer glued
  to g makes the last pull 3 blocks), so it does not solve transport by itself.

## 22:31 directions for the next session (02:35)
1. PL1 skeleton + PL2 riders: the PL1 PQOUD skeleton (`pl1_constructor_20261202/skeleton`) moves
   P seven times per period (+Y, +X, +X, +Y, -Y, -X, -Y). At PL2 every one of its 13 actions may
   carry one more block, so observers riding in line with a moved piece pulse at each ride.
   Problem: a rider follows only moves along its line axis, glue needs a slime (3 blocks), and a
   pushed/pulled piston never collects a slime next to it. Worth a paper pass: which of the 17
   demanded pulses (stage, cell) can riders supply, with glazed relays for fan-out.
2. Core + train with -X shuttles for Z, Y, V (core7line events in u, L = 7, rear a: A 7a,
   Q 7a+11, V 7a-8, Y 7a-15/-16 (z = 5/6), Z 7a-26/-27). A shuttle fired with A (next to g2 at
   tau 0) sends pulses to 7a-16 (col a-2, tau 2) and 7a-11 (col a-1, tau 4): the first one is
   exactly Y's fire for z = 6. Missing: V, Z, and the shuttle's own hop at tau 4.
3. Monotone L = 6 eye-line/relay family (14 pistons) as a finite check, if the user agrees that
   counts as filling a fixed layout rather than a blind search.
4. Lean: the u-calculus lemma for inchworm networks is abstract and short; the useful Lean target
   is the general monotone conjecture, which needs the rod/relay cases worked out on paper first.

## 22:33 theorem (paper): no monotone PL2 flyer has period L <= 6
Monotone = every block moves +X exactly once per period.
1. L = 6 is rigid: a piston moved at T must be state 0 again by T+5, so a pusher fires at T+2
   and pushes then; a puller fires at T+2 and pulls at T+4.
2. No trains at L = 6 (Y may fire only at z+3: Z's arm is removed at z+2 and a failed pulsed
   extension never retries; then Z refires at >= z+7). So no links, no pistonless bodies, no
   rods or redstone blocks: power is observers only, every body holds exactly one piston.
3. Body types left (others race or double-move): E = [O, P] eye line and Rl = [S, P] relay
   line (pushed, offset -2), {g, P} / {g, Q} glued and single pushed (-1), {g, P} / {g, Q} glued
   and single Q pulled (+2), [Q, g] in-row pulled (+3). Observers only in E (a slime next to an
   observer at the slime's move collects it), non-sticky relays only in Rl.
4. Fan-out: a relay's back face is its pusher's arm at the pulse snapshot, so a fed relay fires
   <= 4 pistons (own P + 3 sides; the 4th side is the feeding observer); a relay fed twice keeps
   its own P extended into its next move. An unused observer fires 1 piston.
   With a eye lines and b relay lines (b <= a): fires <= a + 3b.
5. Mover-cycle balance at L = 6: 5 v2 + 8 v3 = 8 e2 + 5 e1 (summed over cycles), e2 = a + b.
   Fires needed = #pistons = #bodies = e2 + e1 + v2 + v3. Substituting v3:
   b >= a + (13 e1 + 3 v2)/8. With b <= a: e1 = v2 = 0, so no cycle ever switches between pushing
   and pulling (a line or single push moves a pusher, an in-row pull moves a puller), and a
   push-only or pull-only cycle violates the balance. **Contradiction.**
L < 6 is impossible for any piston that acts (fire >= T+2, retraction finished >= fire+3, state 0
again by T+L-1). Re-checked at 22:40: the mover-cycle law (sum off = #ascents: x_i at T_{i+1} is
c_i + [T_{i+1} > T_i], the c terms telescope), ascents = (2p + q)/3 at L = 6, and the body list
(observer cargo [Q, O] and [Q, S] need an inchworm, which races at L = 6; {g, glazed} is not a
body). So monotone PL2 flyers need L >= 7, where trains, rods and slack timing come back.

## 22:36 transport ledger with shuttles; the 5-block "train + shuttle" (paper)
- Ledger when every body still nets +1 per period: #shuttle pistons + #pistonless bodies <=
  #2-piston bodies (= #trains). A shuttle piston moves no body forward, so each shuttle needs a
  train, just like a pistonless source body.
- Cheapest pairing: the train's V pushes the -X shuttle pair [X, W] (observer X, sticky W facing
  -X) instead of a pistonless line. One row, 5 blocks: Z, Y, V, X, W. Period (L >= 8):
  V fires v (X, W +1; X pulses v+2), W fires w >= v+3 (X back; pulse w+2), W retracts w+2
  (X home; pulse w+4), Z fires z in [w+3, v+L-2] (Y, V +1), Y fires >= z+3 and pulls Z.
  All five blocks advance +1. Needs 4 fires (v, w, z, y), X gives 3 pulses: one short, and W can
  never be fired by X (w would have to be v+2, which races V's arm). Two copies keep the 3:4
  ratio. A glazed relay for fan-out would close the count but every action here is full.
- So: pulses per piston ~ 3/4 in the best non-monotone unit found so far; a working design needs
  one more pulse per unit (a relay slot, or a second shuttled observer riding for free).

## 22:42 u-sum check kills the double-shuttle unit; PL1 riders look poor (paper)
- u-sum lemma (any model, any network): a pulse fires a piston only in the same cell at the
  same tick, so matching each fire f to its pulse p gives u_f = u_p + L e_p (e_p = +-1 if the
  observer faces +-X, else 0). Summing: sum_f u_f = sum_p u_p + L sum e_p, with pulses counted
  with fan-out multiplicity. Copies of one unit at other (dx, dt) only reshuffle the matching,
  so the sum condition holds per unit type in any network of copies.
- Train + double shuttle (W fires twice: v=0, w, w', z, y; 5 fires, X gives 5 pulses: balanced
  count). Fires u: 2L, 5L-w, 5L-w', -z, 2L-y. Pulses u: 4L-2, 3L-w-2, 4L-w-4, 3L-w'-2, 4L-w'-4.
  Difference = -4L + 14 + w + w' - z - y <= -4L + 2 (z >= w'+3, y >= z+3). X facing -X would
  give sum e = -5 but in-row it only faces V's front (never powered), so X faces +-Y/+-Z,
  sum e = 0: impossible in every network of copies. The pulses sit ~4 cells too far forward:
  the rear piston Z needs a pulse in column 0 and nothing moves there but Z.
- PL1 skeleton + PL2 riders (direction 1): of the 13 PQOUD actions only the 7 pushes can carry
  a rider (a sticky pull drags only its target without slime). A rider must also return each
  period along the same pushes; the push directions (+X, +Y, +X, +Y, +X, -X, -Y) hit different
  cells, so one rider rides at most ~2 actions: ~2 pulses against 17 needed. Dropped.
- Proposal for the user (a search, so not run): a power-aware PL2 move game (movegame rules at
  PL2 plus "a piston may act only when an observer moved onto a cell facing it in the previous
  step"). A "no cycle" answer in a box would be a necessary-condition result, like PL1's.

## 22:45 Lean: counting core of the L <= 6 monotone theorem
- `formal/Formal/PL2/MonoL6Count.lean` (`FF.PL2Mono.no_flyer_L6`, builds, no sorry): from the
  per-cycle balance 5 v2 + 8 v3 = 8 e2 + 5 e1, pure cycles when e1 = v2 = 0, nonempty cycles,
  e2 = a + b, b <= a and fires <= a + 3b, derive False. Scope: arithmetic only; the hypotheses
  are the paper facts of the monotone model at L = 6 (not derived from Sim.lean).

## 22:48 general (non-monotone) frame: causal cycles and pulse travel (paper, for 02:35)
Holds in sim.rs semantics for ANY PL2 machine, no monotone assumption.
- Every fire has a cause at the same tick: an observer pulse (moved 2 ticks before), a rod that
  arrived 2 ticks before, or the piston's own arrival next to a rod 2 ticks before. Pulses do
  not wait (angry is cleared), so following causes backwards from any fire gives, mod the
  period, a causal CYCLE of events. A cycle spanning k periods has sum dt = k L, sum dx = k.
- Step table (piston fires at (x, f); the moved block's next caused fire at (x', f')):
  * +X push, block x+1 -> x+2 or x+2 -> x+3: dt 2, dx +2 / +3 (plus the target offset e).
  * -X sticky pull, block x-2 -> x-1 (glue: x-3 -> x-2): dt 4, dx -1 (-2).
  * -X push (shuttle out), x-1 -> x-2: dt 2, dx -2.  +X sticky pull: dt 4, dx +1.
  * sideways push / pull: dt 2 / 4, dx 0 (glue neighbours +-1).
  * observer -> piston: same tick, dx = e in {-1, 0, +1} (+-X facing; relay adds one more).
  * rod release: a piston held by a rod retracts 1 tick after the rod moves (odd lag; a held
    sticky pulls at m+1, its pulled observer pulses at m+3). Rods are the only delay element.
- So pulses must travel at exactly 1 cell per L ticks on average, while a push step alone runs
  at ~1 cell/tick forward. Every cycle needs pulls / -X shuttles / sideways steps to slow and
  reverse it: e.g. L = 8: push (+2, 2) + pull (-1, 4) + sideways (0, 2) = (+1, 8).
- Next session: enumerate (by hand) the short cycles with sum (dx, dt) = (1, L) for L = 7..10
  and check which ones also close the transport ledger; rod releases (odd lags) are the one
  ingredient the monotone theory never used for timing.

## 22:49 general pulse/transport ledger: observers alone are always ONE short (paper)
Setting: rear {A, g2} pulled by Q (the only way to advance a rear layer, `Formal/PL2/Needs.lean`),
k +X pushers (A among them) each pushing a full line of 2, s sideways (or -X) sticky shuttles
each moving one observer out and back, o' other observers, r relay blocks with fan-out m_j.
- Blocks n = k + 2 + 2s + o' + r; +X capacity 2k + 2 (every action full) = n, so
  k = 2s + o' + r.
- Fires per period = k + 1 + s = 3s + o' + r + 1.
- Pulses (with fan-out) = 3s (shuttled observer: +X move, out, back) + o' + sum (m_j - 1).
- Pulses >= fires  <=>  sum (m_j - 2) >= 1. Without relays the machine is exactly one pulse
  short for every s and o' (this generalises the 3:4 of the train + shuttle unit). Extra
  pullers ({g, X} + Q: +2 blocks, +2 capacity, +1 fire, +0 pulses) and half-full pushes only make
  it worse. Two observers cannot share one shuttle (the sticky pulls back only the block on its
  arm; gluing them needs a slime: 3 blocks).
- So a self-powered design needs **one relay that fires >= 3 pistons in the same tick** (or a
  rod out-cell, which fires up to 4 neighbours at s + 2 and costs no observer), together with
  shuttles. Counts close at e.g. s = 1, o' = 0, r = 1, m = 3: k = 3 pushers, n = 8 blocks
  (A, g2, Q, P2, P3, S, O, relay), 5 fires, 3 + 2 = 5 pulses. (The slime-free core [A, Q]
  where A pushes [Q, x] and Q pulls A alone gives the same ledger with n = 7.)
  Three simultaneous fires = three pushers in parallel rows, or two pushers and the shuttle.
- Monotone theorem does not apply (sideways moves), so this is the design target for 02:35:
  pin the 8-block layout by hand, then check it in the sim.
- Correction (23:02): Q cannot be pushed in-line (the cell behind Q is its arm cell / g2), so
  with the rear {A, g2} Q must be glued: the compact core {A, g2} + {g, Q} (A pushes {g, Q}).
  Redoing the ledger with that core: n = k + 3 + 2s + o' + r, capacity 2k + 2, so
  k = 1 + 2s + o' + r, fires 3s + o' + r + 2: TWO short without relays, sum (m_j - 2) >= 2
  needed. The slime-free core [A, Q] (A pushes [Q, x], Q pulls A alone) is the one with the
  single deficit and n = 7 in the example (A, Q, P2, P3, S, O, relay).

## 22:51 rear lemma (paper, general PL2, no monotone assumption)
- The rear layer (min x) advances only by pulls of sticky -X pistons two cells ahead
  (`Formal/PL2/Needs.lean`). A +X piston R firing in the rear layer needs its power from a side
  neighbour in the SAME layer (its front cell never powers it, behind is empty): an observer,
  a relay solid or a rod there.
- That source is itself a rear-layer block, so it must leave by a pull too. Glued to R's slime
  it makes 3 blocks (PL2 fails); a glazed relay cannot be pulled; a second puller costs a
  piston that needs its own pulse at column a + 2. The remaining way: the source **visits** the
  rear layer, arriving by a -X move and leaving by the sticky retraction that brought it back
  (`shuttle_back.py`: W at a + 2 pushes X from a + 1 to a, X pulses there, W pulls it home).
- A rear layer with no firing piston needs its puller Q to be transported: a -X piston can be
  pushed in-line only by a +X piston directly behind it, which is then what Q pulls (inchworm
  [P, Q]: P is a firing rear piston again), so Q must be glued ({g, Q} pushed) or pulled by a
  second puller.
- Consequence for the 02:35 design: the rear pusher A takes its pulse from a -X shuttle's back
  pulse (u = u_W - 2L - 2), or the design pays a second puller. This is the concrete reason all
  earlier rears needed an injected or outside pulse.
- Correction (22:56): the side source may be the rear group's own slime g2 used as a relay. g2's
  neighbours are A, three rear-layer cells and Q's arm cell (a+1, s), so an observer feeding g2
  must sit in the arm cell while Q is retracted, facing -X, and leave before Q fires. It can
  arrive there SIDEWAYS (column a+1 is not the rear layer): a sideways sticky shuttle at
  column a+1 drops O into the arm cell, O pulses into g2 (A fires), and the shuttle pulls O out
  again before Q extends. So the rear options are: -X visitor into the rear layer, or sideways
  visitor into Q's arm cell feeding g2, or a second puller.
  Caveat: right after a pull, Q sits next to g2 (its arm was in g2's new cell), so the arm cell
  is Q's own cell until Q advances. In the compact core A's push is what advances Q, so at A's
  fire g2's front neighbour is Q: the arm-cell option needs Q advanced by another piston first.

## 22:56 Lean: rear power source (real power stage, any model)
- `formal/Formal/PL2/RearSource.lean`, `FF.rear_source_side` (builds; axioms propext,
  Classical.choice, Quot.sound only): a powered `+X` piston with no block at smaller X has a
  side neighbour (dx = 0) that is a solid relay, rod, redstone block or observer. This is the
  first half of the 22:51 rear lemma, proved from `pistonPowered` in `Formal/Sim.lean` with no
  monotone assumption. Second half (that source must be pulled or only visit) is still paper.

## 22:57 rear option 1 (-X visitor) checked against both cores (paper)
- Compact core {A, g2} + {g, Q}: the visitor X (beside A, row t next to A's row r) has its
  home at (a+1, t), which is next to g at (a+1, r) for every t next to r. X returns home when W
  retracts at w+2 = tau 0, the same tick A pushes g: if W's turn comes first, g collects X
  (3 blocks, push fails). Race, so not every order.
  CORRECTED 23:10: put X in a row t next to g2's row s but NOT next to A's row r (3D:
  r = (1,1), s = (1,2), t = (2,2)); X's back pulse hard-powers g2, which powers A. X's home is
  then not next to g, no race: `rear_visitor_compact.py`, 20/20 x 8.
- Slime-free core [A, Q] (A pushes [Q, x], Q pulls A alone): no slime, no collection. A's pulse
  from X's back pulse works (W fires at -2). But in row t, X sits behind W, so X advances only
  when W pulls it (W must first be pulled ahead by a puller P_W at a+4), so W fires twice per
  period and P_W needs its own pull or glue: a puller chain again. Q's pulse cannot come from
  the slot x (an observer or rod there fires Q at tau 2, racing A's arm).
- Every direct trigger from A's push lands at tau 2, exactly when A's arm starts retracting;
  anything that needs A's arm cell must be fired by a source moved at another time.

## 22:58 tau-2 race verified in the real sim (`race_q2.py`)
- [A, Q, O] in one row, O facing Q's back, A pulsed at 0: A pushes [Q, O], O fires Q at 2.
  8/20 runs Q extends and pulls A at 4; 12/20 runs Q's extension fails (A's arm still there)
  and never retries. So "a source moved by A's push fires a piston at A's arm start" is
  order-dependent, as the paper said; designs must avoid it.

## 22:59 rear option 2 (sideways visitor in Q's arm cell) sketched (paper)
- Q must advance before A fires, so {g, Q} is pulled by a second puller Q2 (a pusher behind g
  would sit in the rear layer); g's row must differ from A's row (else g collects A).
- The visitor O lives at column a+1 (home h next to the arm cell, shuttle S beyond h). O and S
  are at column a+1 with nothing that can push them (column a is the rear layer), so each needs
  its own pull (no glue: a slime there would touch g2's side or the arm cell). O cannot stay in
  the arm cell: Q's extension would push O into g2 (O + g2 + A = 3, fails).
- Cost: Q2 + two more pullers for S and O, all needing pulses: worse than option 1.
- Summary of the rear: every option found costs at least one extra puller per rear source.
  The rear is "transport-poor" (only pulls reach it), so the pulse economy of the rear, not of
  the whole machine, is the binding constraint. Next session: count pulses and pulls for the
  rear neighbourhood only (columns a .. a+3) as a local ledger.

## 23:02 Lean: rear source for any facing
- `FF.rear_source_any` (same file): a powered rear piston facing d takes power through a face
  e with e != d and e != -X. So a sideways or -X piston in the rear layer may be powered from
  column a+1 (its +X face), unlike a +X piston (`rear_source_side`, dx = 0).

## 23:06 MILESTONE (partial): self-fired slime-free core with a -X visitor rear (`rear_visitor.py`)
- Real sim, 20/20 (5 seeds x 4 phases) x 8 periods, L = 12, 5 blocks: core [A, Q] in row r,
  shuttle row t: observer X (faces -Y), W (-X sticky), P_W (-X sticky).
  * W pushes X back beside A (tau 10); X's back pulse fires A at 0 (A pushes Q).
  * P_W pulls W +1 (fires 0, pull 2); W fires again at 4 with a gap and pulls X +1 at 6;
    X's transport pulse fires Q at 8; Q pulls A at 10.
- BOTH core pistons are fired from inside, and the rear (A) is powered by a rear-layer
  visitor, exactly as the rear lemma predicts. Still injected: W twice (tau 10, 4), P_W (0) and
  P_W's hop (teleport). That is MORE outside help than core7line (1 pulse + 1 hop), so it is not
  a better artifact; it is the first working rear of the non-monotone kind.
- First try (L = 11) failed: W was pulsed on the tick P_W finished moving it (moving pistons
  ignore power). Rule: a piston moved by a mover that finishes at f can fire at f + 1 earliest.
- Spare pulse: X's home pulse (tau 2, column 1) hits A's arm head. Missing u values: W shuttle
  2L + 2, W pull 3L - 4, P_W 4L; the only free pulse has u = L - 2.

## 23:10 compact core self-fired through the g2 relay (`rear_visitor_compact.py`, 20/20 x 8)
- Same timing as `rear_visitor.py` (L = 12), compact core {A, g2} + {g, Q} in rows r, s; the
  shuttle row t = (2,2) touches s, not r. W pushes X back beside g2 at tau 10; X's pulse
  hard-powers g2 and A fires at 0 (Q, next to g2, faces it and is not powered). X's transport
  pulse at 8 fires Q directly. Injected: W x2, P_W, P_W hop (as before).
- This is rear option 2's relay idea done from the rear layer: the visitor feeds the rear
  group's slime instead of the piston. Both cores now have a working non-monotone rear.

## 23:11 what the visitor rears still owe, and why (paper)
- Both visitor rears need, per period: W's shuttle fire (u = 2L + 2), W's pull fire (3L - 4),
  P_W's fire (4L) and P_W's +1. The only spare pulse (X's home pulse, u = L - 2) is at the
  wrong column. Core bodies are full, so nothing in the core can help.
- X can only be advanced by W (it sits behind W, and any slime next to X at a core move would
  collect it: 3 blocks). W can only be advanced by a pull (P_W) or glue (a slime beside W pushed
  from column 1, whose pusher then needs its own advance). W cannot shuttle and be pulled in
  one fire (an extended piston is immovable), so W fires twice.
- So the shuttle row is itself a small machine needing 3 pulses + 1 advance per period. The
  ledger (22:49) says this only closes with relay fan-out; the next session should design the
  shuttle row's supply as a second "core" whose spare pulses feed W and P_W, using the u table
  above as the target list.

## 23:11 near miss: the slime-free core's free slot can fire P_W (paper)
- In `rear_visitor.py` A pushes only Q, so A's line has one free slot. Put observer O2 there
  (A pushes [Q, O2]; O2 lands at column 3 of row r at tau 0, pulses at 2, facing +X).
  Constraints for the shuttle row: W idle from 1, so P_W fires at p >= 0 and W's pull fire at
  w2 >= p + 4. O2's pulse has u = 4L - 2 (facing +X) = P_W's fire at p = 2: timing fits.
- Geometry: O2 faces (4, r); P_W sits at (4, t) next to it. A slime g_P at (4, r) glued to P_W
  would relay O2's pulse into P_W (slime is a relay solid). Blocker: {g_P, P_W} must advance +1
  per period before A's next push (else A would push Q, O2, g_P, P_W). Nothing there can push
  it, and a pull needs another puller. Still the cheapest lead for removing one injection.
- W's pull fire (u <= 3L - 4) cannot use O2 (u = 3L - 2): off by 2 ticks, forced by
  "W idle at 1, P_W pull >= 2, W fire >= pull + 2".

## 23:14 no teleports: `rear_visitor_y.py` (20/20 x 8)
- The near miss above, half done: A's free slot carries a pusher Y (A pushes [Q, Y]); Y pushes
  {g_P, P_W} (slime g_P glued to P_W) +1 at tau 4. Every move is now physical.
- 7 blocks: A, Q, X, W, P_W, Y, g_P (5 pistons, 6 fires per period). A and Q self-fired;
  injected pulses W (10), P_W (0), W (4), Y (4). No teleports.
- g_P is a relay next to P_W: anything that hard-powers g_P at tau 0 fires P_W. Y faces g_P
  (front), so it is not powered through it. Open: sources for W x2, P_W (via g_P) and Y.

## 23:15 capacity bookkeeping for rear_visitor_y (paper)
- +X capacity: pushers A [Q, Y], Y {g_P, P_W} = 4; pullers Q (A), P_W (W), W (X) = 3 (no glue,
  1 block each). Total 7 = n: exactly full, like every design so far.
- Net spare per piece: a pusher +1 (moves 2, is 1 block); a glue puller 0 (moves itself + its
  slime); a glue-free puller 0; every observer, rod, relay or slime -1. So adding any source
  block needs a new pusher, whose fire needs a pulse: the 22:49 ledger again.
- Ideas tried on paper for W's pull fire at 4: a rod at (3, y3) fires W on arrival (W moves
  into (3, t) at 2) and holds it until the rod leaves (its departure then times X's pull), but
  the rod needs its own +1: no spare capacity. Y and W both fire at 4 but sit in adjacent cells
  (no common relay cell).

## 23:15 directions for 02:35 (supersede the 22:31 list)
1. Start from `rear_visitor_y.py` or `rod_rear.py` (7 blocks, fully physical, A and Q self-fired, 4 injected
   pulses: W at 10 and 4, P_W at 0, Y at 4; L = 12). Goal: remove injections one at a time.
   Targets in u = L*col - tau: W 2L+2 and 3L-4, P_W 4L (or any source hard-powering g_P at 0),
   Y 3L-4. Capacity is exactly full, so each new source must come with a pusher (+1 spare).
2. Use relays for fan-out (22:49 ledger: the slime-free core needs sum (m_j - 2) >= 1): g_P is
   already a relay next to P_W; look for pistons that can share its tick.
3. Rods as holds (the only delay element): a rod in X's place fires A and Q on arrival and
   holds them; departures then set retraction times. Paper first.
   (23:21: the four-core rod visitor fails by one tick; rod fan-out itself is verified in
   `rod_fan4.py`.)
4. Lean: rear lemma second half (the side source must be pulled with the rear group or visit
   by a -X move), using `Formal/PL2/Needs.lean` and `RearSource.lean`.

## 23:16 ledger for closing rear_visitor_y; diagonal rows share relays (paper)
- From rear_visitor_y (capacity 7 = blocks 7, fires 6, usable internal pulses 2): adding a
  pushers, b sideways shuttle units (S + observer: 3 pulses) and relays with fan-out m_j needs
  a >= 2b + r (capacity) and 2 + 3b + sum (m_j - 1) >= 6 + a + b, i.e. sum (m_j - 2) >= 4.
  So: one relay firing 5 pistons in one tick plus a little, or several fan-out-3 relays.
- Geometry: two pistons in rows that are diagonal in (y, z), e.g. (1,1) and (2,2), at the same
  column share two relay cells ((2,1) and (1,2)). Adjacent rows share none. In rear_visitor_y
  W and Y both fire at tau 4 but their rows must be adjacent (g_P glue), so they cannot share.

## 23:17 idea: four slime-free cores around relay hubs (paper, blocked at the rear)
- Four rows [A_i, Q_i, x_i] around a centre row (y0, z0). A relay R in the centre at the A's
  column fires all four A_i with ONE pulse; a relay R2 at the Q's column (after the push) fires
  all four Q_i. Fan-out 4 twice: 8 fires from 2 pulses, which the ledger loves.
- Blocker: R sits in the rear layer, so it must be pulled (centre-row puller Q_c, arm cell
  (a+1, centre)) and its feeder O_R must touch R at tau 0: R's free neighbours are only behind
  (outside), the arm cell (occupied by Q_c's arm whenever R can be pulled while the A_i are
  still extended, the only time slime R would not collect them), or a side cell (taking one
  A_i's place, and itself rear layer). With three cores the free side cell is rear layer too.
- Worth a second look with R2-type hubs away from the rear (the Q side has no such problem).

## 23:18 (was the top lead; FAILS by one tick, see 23:21) a ROD visitor serving four slime-free cores (paper)
- Replace the visitor observer X by a rod. A rod powers EVERY adjacent piston (not its front),
  so the rod at its back cell (0, t) fires the A_i of up to four cores in the rows around t,
  and at its transport cell (2, t) it fires all four Q_i: fan-out 4 at both core columns with
  no relay and no observer. The four free slots of the cores give 4 spare capacity (one goes to
  Y, which pushes {g_P, P_W}); 3 spare slots remain for sources feeding W, P_W, Y.
- Timing problem found: a rod HOLDS. Q_i stay extended until the rod leaves (2, t) at the
  shuttle s, so they pull at s+1 and the A_i stop moving at s+2, but the rod leaves the back
  cell again at s+2 (W retracts), so the A_i may never see it. Needs a timing table: options are
  a rod for the A_i plus an observer for the Q_i, or holding W longer (W held by a rod too).
- Check `rod_shuttle.py` for the exact hold/release ticks before building.
- (23:19) Rod timing from `rod_shuttle.py` (verified gadget): a rod visiting a cell for 2 ticks (out at
  s, back at s+2) gives a neighbour one clean fire: extend s+2, retract s+4. A piston held by a
  rod retracts at departure + 1 and re-arms at arrival + 2. In the four-core plan the rod's
  "home" for the Q_i is its transport cell, where it stays from W's pull until the next shuttle,
  so the Q_i release is locked to the shuttle tick and the A_i are still moving when the rod
  leaves the back cell. Conclusion: rod for the A_i (fan-out 4), but the Q_i need another
  source (an observer riding in a slot, or an R2 relay hub on the Q column fed by one).

## 23:21 rod visitor fan-out 4 verified (`rod_fan4.py`, 20/20 identical)
- W (-X sticky) pushes a rod back one cell at 0; the four +X probes around the back cell all
  extend at 2 and retract at 4 (W pulls the rod home at 2). One injected pulse, four clean
  fires, no relay, no observer. Confirms the A-side half of the four-core lead.
- (fixed later, see gadget script fix) Script cosmetics: tick-0 action coordinates printed
  with the pre-save offset, and the tick-0 injector is not removed (it is unpowered after the
  tick and touches nothing here).

## 23:21 the four-core rod lead fails by one tick (paper, structural)
- Slime-free cores: A_i next to the rod's back cell forces rows r_i next to t, so the Q_i (same
  rows, column 2) touch the rod's transport cell and are HELD from the rod's arrival until it
  leaves at the next shuttle s'. Release: Q_i retract (and pull) at s'+1, the A_i stop moving
  at s'+2 (end of Q's move), but the rod leaves the back cell at s'+2 (W retracts) - the A_i
  never see it unmoving. Moving W's fire moves both ends together: always one tick short.
- Compact cores with a rod next to A: the rod comes home at s+2, the tick A pushes g, and its
  home is next to g: the same tau-0 race as the observer version (order-dependent). With the
  rod feeding g2 instead (row t next to s only) the rod's home touches Q (1, s) before A's push
  -> Q powered at 0, fires at 2: tau-2 race. So rods do not fit the compact core either.
- Keep: rod fan-out is real (rod_fan4.py); it needs pistons whose release does not depend on the
  same rod. Rod visitors for A_i + observer-fed Q_i (rows of Q not touching t) is the only
  variant left, and slime-free cores cannot separate the rows.

## 23:24 rod as a PASSIVE rear block (`rod_rear.py`, 20/20 x 8, L = 9)
- Fix for the 23:21 failure: do not shuttle the rod. The rod sits in the rear layer next to
  A's arrival cell and is pulled +1 once per period by W (W fires once, not twice). A arrives
  next to it (Q's pull at 7), fires at 9 = L by adjacency, and is released when W pulls the rod
  on at 1 (A retracts at 2). The rod is a pulled rear block, so the rear lemma is satisfied
  without any visitor.
- 7 blocks: A, Q, Y, g_P, rod, W, P_W; fully physical. Injected: W (8), P_W (1), Y (5), Q (5).
  Same count as rear_visitor_y, but W fires once, and the A side scales: one rod touches the
  A's of up to four cores (rows around t), fan-out 4 by arrival (cf. rod_fan4.py).
- Q's hub cell (2, t) is W's arm cell / the rod's next cell, so the four Q's of a four-core
  version cannot share a relay there. Next: Q sources (observer in a slot? diagonal relay cells
  with two cores in perpendicular rows).

## 23:28 four cores share one rod rear (`rod_rear4.py`, 20/20 x 8, L = 9)
- 13 blocks: four slime-free cores [A_i, Q_i] in the rows around t = (5,5); row t holds the
  rod, W, P_W; core 1's slot holds Y, which pushes {g_P, P_W}. The rod, pulled once per period
  by W, fires all four A_i by arrival. Fully physical.
- Fires per period 11 (4 A, 4 Q, Y, W, P_W); 4 internal (the A_i), 7 injected (Q_1..Q_4 at 5,
  Y at 5, W at 8, P_W at 1). Injected pulses per core: 1.75 (rod_rear.py: 4).
- Free capacity: the slots of cores 2-4 (3 blocks). The four Q_i fire together at 5; pairs in
  perpendicular rows share a diagonal relay cell ((2,(4,4)) for Q_1, Q_3; (2,(6,6)) for Q_2,
  Q_4), but those cells are outside every core row, so slots cannot carry relays there. A slot
  block sits at its Q's back (+X face): a slot relay powers its own Q.
- Next: find one source event at tau 3 (Q fire 5) reaching the four Q_i, using the 3 free slots.

## 23:30 free slots in rod_rear4 cannot reach the injected pistons (paper)
- A slot block of core j lands at (c+3, r_j) at tau 0 (c = A's column); an observer there
  pulses at 2. Its reachable pistons: Q_j (its back; tau 2 races A's arm), (c+4, r_j), the
  outward cell, and (c+3, t). W sits at (c+2, t) whenever it fires (it pulls the rod from c),
  P_W at (c+4, t), Y at (c+3, r_1) in a row not adjacent to r_j: none is reachable, and a slot
  rod would ride with Q_j (permanent power). One column off in every case.
- A second rod for the Q's cannot work either: Q sits in column c+2 all period, so a rod that
  touches it only briefly must move +2 and -1 per period (a shuttle again).

## 23:31 checklist 2.2: one emitter at PL2 without glue (paper port of PL1 THEORY 1.20)
- PL1 proof (`formal/Formal/PL1/OneEmitter.lean`): (1) a powered piston S facing d is
  powered from S+e (e != d): R = S+e, or a solid at S+e with R = S+e+f. (2) R is never pushed.
  (3) Bounds EBnd B M (all blocks <= M, R <= B, frozen -X pistons <= B+1) are kept when
  B + 4 <= M, so the run advances by a bounded amount.
- At PL2 without slime/honey a push moves the line S+d, S+2d. Step 2 still holds: R = S+2d
  would need S+e = S+2d (impossible) or e + f = 2d with e != d (impossible). Pulls without glue
  move one block. Step 3: a powered +X pusher has x <= B+2 and its second block lands at
  <= B+5, so take B + 5 <= M; a -X piston extends only at x <= B+1 and its pull lands at <= B.
  So: **a glue-free PL2 machine with one emitter cannot fly** (paper; Lean port should only need
  the PL2 move-set lemma for glue-free pushes, cf. `Formal/PL2/Rows.lean`).
- The glue loophole, precisely: with slime, a pushed slime next to R collects it, so R can be
  pushed by a piston R powers (R glued beside the pushed line). That is exactly how the
  compact core / PL3 bank flyers carry their observers, and why PL2 designs fight over slots.

## 23:32 gadget script fix (rod_fan4, race_q2, shuttle_back, relay_net)
- Tick-0 injectors are now removed in the post-load frame and trace coordinates use the saved
  file's frame. Re-run: same results (rod_fan4 20/20 four fires at 2; race_q2 8/12 split;
  shuttle_back and relay_net 20/20 as before), no leftover injector blocks.

## 23:37 Lean: push half of the 2.2 port (general model, glue-free)
formal/Formal/PL2/PushReach.lean: `push_reach` (a glue-free +X push moves only its own row, every moved
block at x <= pos.x + pushLimit), `push_reach_pl2` (lands at <= pos.x + 3 at PL2), `push_misses_side`
(a +X pusher never pushes the block on a non-front side, so the rod/redstone block powering it stays put:
step 1 of the port). Pull half was already `pull_single` (Rows.lean). Still open for the full port: the
frozen -X piston bound (B+1 at PL1) and the turn induction with B+5 <= M. Axioms: propext, Classical.choice,
Quot.sound. `lake build Formal` passes.

## 23:39 Lean: push in any direction (general model, glue-free)
PushReach.lean: `push_ray` (a push along any d moves only blocks at pos + k*d, k >= 1) and
`push_misses_side'` (a pusher in any direction never pushes the block on a non-front side, so never its rod or
redstone source). Port plan for 2.2 (copy of PL1 `turn_bnd`): R never pushed (`push_misses_side'`); pulls are
single (`pull_single`, any PL); +X pusher x <= B+1 so pushed blocks land <= B+4 (`push_reach_pl2`); frozen
-X pistons <= B+1 as at PL1. Needs NoGlue from the no-solid hypothesis. Deadline moved to 06:00 by the user (23:39).

## 23:43 Lean: 2.2 one-emitter theorem at PL2 is proved (general model)
formal/Formal/PL2/OneSource2.lean, `FF.pl2_one_source_adv`: push limit 2, no observer, no slime/honey/
smooth stone/glazed, at most one rod or redstone block, calm tick starts (as at PL1) => the run never advances
by more than a constant, under every update order. Any pistons, any facings, blocks may move any way (NOT the
monotone model). Bounds Bnd B M with B + 4 <= M (PL1: B + 3). Proof = PL1 turn_bnd with three swaps:
`push_misses_side'` (R never pushed), `pulled_mem_ng` (pulls single without glue), `push_reach_pl2`.
NoGlue is carried inside the tick by KindsOK. Axioms: propext, Classical.choice, Quot.sound.
Consequence for design: a PL2 flyer needs glue, an observer, a hard-powered solid, or >= 2 rod/redstone
sources. All our machines use slime (g_P) or >= 2 sources, consistent with this.

## 02:37 u-game search tool (tools/pl2_ugame.py), v1-v3 results (monotone + observer visits)
- Model: every block advances +X once per period on its track (u = L*x - arrival), observers may
  also make one shuttle visit per period (sticky W pushes O out -X or sideways and pulls it back).
  Pistons P (+X), Q (-X sticky), W (shuttle); sources rods, observers, glazed and slime relays,
  visit pulses; moves push1/push2, pull, glue. Need-driven DFS over difference constraints, then
  snapshot-exact one-period check and the real sim (20 seeds x phases, 4 periods).
- **Pipeline check: at --pl 3 the search rediscovers bank/pl3/compact_slime (L = 6, 6 blocks,
  3 symmetry classes), all 20/20 in the real sim.** So the PL2 zeros below are real for the model.
- PL2 results, 0 closed designs everywhere:
  * v1 (monotone, no relays): seed Q L = 7 nmax 10, compact L = 7 nmax 13 grid 4.
  * v2 (+ glazed relays, observer visits; no slime relays): seeds Q, P nmax 10 and compact
    nmax 12 (grid 4), L = 7..12 (ugame_runs/v2_*, ~30M nodes each).
  * v3 (+ slime relays, multi-glue for PL > 2, root symmetry): running in the background
    (sweep3.sh: Q/P nmax 10-11, compact nmax 12, L = 6..12).
- Model limits: visits only for observers, pistons never visit, no same-row power sources.

## 03:12 u-game v3/v4/v5 (search made smarter, per the user's request)
- v3 complete: seed Q (every flyer has a -X puller by the mover-cycle law, so this seed covers
  all designs whose puller can sit in the centre of a 3x3 row grid), nmax 10, slime and glazed
  relays, observer visits, L = 6..12: **0 closed designs** (~10M nodes each, ugame_runs/v3_Q_*).
- v4 (running, sweep4.sh): rotation-symmetric designs. One quotient block stands for its orbit
  (4 or 2 copies, equal u), so a centre-row rod / relay feeds 4 pistons at once - the fan-out the
  22:49 ledger asks for - and a 9-block quotient is a ~33-block machine. Sanity: at --pl 3 the
  sym-4 search finds 4-copy compact_slime machines (24 blocks), 20/20 real sim.
- v5 (running, sweep5.sh): diagnostic "how close": allow 1 injected pulse or 1 injected move.
  At nmax 7, L = 9: 1 pulse gives nothing, 2 pulses give the bare compact core (as known).

## 03:16 model gap closed: same-row observers
- Power options so far had observers only in side rows. Added: an observer in the piston's own
  row at its back, facing it (behind a P facing +X, e = u_P - u_O - L + 2; at a Q's +X side facing
  -X, e = u_Q - u_O + L + 2). Same-row rods are useless (paper: a rod behind P either rides with
  it or blocks its next push; a rod at Q's back rides with Q = permanent hold).
- Sanity unchanged (PL3 still finds compact_slime); PL2 seed Q nmax 8, L = 9: 0 designs.
  Sweep jobs started after 03:16 use this option (v4 jobs from about L = 7 on, v5 all but the first 7).

## 03:40 more power options from sim.rs power_stage (u-game v7)
Re-read `power_stage` in src/sim.rs: solids = slime, honey, smooth stone, glazed (not moving);
a rod or a pulsing observer hard-powers the solid it faces; a piston is powered by a hard-powered
neighbour, a rod or redstone block beside it, or an observer facing it (never through its front).
Added to tools/pl2_ugame.py:
- smooth-stone relays T (pushable AND pullable, not sticky: the relay glazed could not be);
- a rod facing a relay X beside p: p held from its arrival until the first of R, X leaves;
- rod visits (rod_fan4.py): a sticky W pushes a rod out and pulls it back; pistons beside the
  out cell are held for the visit (e = W ext + 2, r = W ret + 2); fan-out up to 4 per visit;
- the checker now also requires a relay to be stationary (is_solid).
PL3 sanity unchanged. v7 sweep (grid 5, nmax 9, seed Q, L = 6..12) running; v6 (same without
these options) was stopped for it.

## 04:08 diagnostics and search fixes
- One injected MOVE (--free-moves 1, L = 6, nmax 8, grid 3): 870 designs close in the u-model,
  each with exactly one u solution (the designs are rigid), and all 870 fail the snapshot check:
  817 by occupancy (two blocks or an arm in one cell), 53 by a blocked -X extension. One injected
  PULSE (--free-pulses 1, nmax 9, L = 6 complete, L = 7..12 ~16M nodes each): nothing closes.
  So in this model the missing piece is a source (pulse) chain, and even a free move leaves only
  geometrically impossible designs.
- Fixes: shuttle pistons W no longer take nested visits (the root list exploded at grid 5);
  the root list is cached for --restarts; u solutions are enumerated in spread order.
- Running until ~05:45: v7 (grid 5, nmax 9, all options, L = 6..12), v8 (randomised restarts,
  nmax 14, grid 5), v4 sym-4 jobs (several L = 9 seeds time out at 25 min, recorded as exit 124).

## 04:18 gadget `rod_relay_visit.py` (20/20 identical)
W pushes a rod (facing -X) back one cell so it faces a glazed block; a probe beside the glazed
block (not beside the rod) extends at W ext + 2 and retracts at W ret + 2. Confirms the v7 timing
for rod visits / rod -> relay power. One rod visit can hold up to 4 pistons beside its out cell
plus up to 4 beside the relay it faces (pulses are cheap; +X transport stays the bottleneck).

## 04:31 randomised restarts are weak; replaced by exhaustive symmetric runs
- Test: at --pl 3, L = 6, nmax 10, 60 random restarts x 5000 nodes do NOT find compact_slime
  (exhaustive nmax 6 finds it in ~5k nodes): the root has thousands of power options and random
  deep dives never come back to small closures. So v8/v9 (random, nmax 12-14) were stopped and
  deleted; they are not evidence. Exhaustive small searches are what works.
- Started v10 (sweep10.sh): 2-fold symmetric designs, quotient nmax 8 (machines up to ~16
  blocks), radius 2, all power options, Q at every quotient row, L = 6..12.

## 04:49 crystals (--torus P): is the obstruction a boundary effect?
- New mode: rows (y mod P, z), so a design is an infinite y-periodic crystal; one period cell
  holds nmax blocks; abstract check only. Sanity: at --pl 3, L = 6 it finds compact_slime
  crystals for P = 3 and 4.
- PL2, P = 4, z in 0..2, nmax 8, L = 9: **0 crystals** (3.6M nodes, complete). So small PL2
  designs do not fail only at their edges: even periodic, edge-free arrangements do not close.
  sweep12.sh runs P = 3, 4 for L = 6..12 (no shuttle visits in this mode).
- v4 (sym-4) stopped at 04:49 to free cores: 46 seed jobs complete (L = 6..10), 0 designs.

## 05:03 the smallest "one move short" structure and why it dies
With one injected move (L = 6, nmax 5) the closures are all the slime-free inchworm
[P, Q, O] (P pushes [Q, O]; O faces -X into Q's back; Q pulls P) with P held by a rod R in a
side row, R's +1 per period injected (or R glued to a slime whose move is injected). Every one
fails the snapshot check at Q's extension: Q is fired by O's transport pulse at tau 2 while P's
arm still occupies Q's front cell - exactly the tau-2 race of `race_q2.py` (8/20 vs 12/20).
The 5-block variants fail by occupancy (the glued slime lands on P's cell). So the closest
self-powered PL2 structures in the u-model are one injected rod move away AND hit the race.

## 05:11 lead for the next session: dodge the tau-2 race with a rod-held Q (outside the u-model)
- Observer-fired pistons do not retry a blocked extension; rod-held ones stay angry and retry
  (sim facts above). In [P, Q, X] put a ROD X in Q's slot: P pushes [Q, X] at 0, Q is held by X
  and retries until P's arm is gone, so no race. Q then retracts (pulling P) only when X leaves
  Q's back, so X must be moved a second time in the period (e.g. pulled +1 by a sticky Q2 two
  cells ahead, or shuttled sideways). That is two moves per period for X: outside the u-model
  (which allows only observer/rod VISITS by a sticky shuttle), so none of the sweeps saw it.
- Budget: P (load 2: Q, X), Q (load 1: P), X needs Q2 or a shuttle W, and P still needs a source
  (a rod beside P or an observer). Cheapest guess: [P, Q, X] + W shuttling X sideways out of the
  slot at Q's release time and back before P's next push = 4 blocks + P's source + movers for W.
- Caveat found on paper right after: whenever X is back at Q's +X face, Q is powered, and once Q
  has pulled P, Q's front is P, so a returning X makes Q push P back (-X). X may only re-touch Q
  together with P's push (X carried in the slot), i.e. X must rejoin the slot by a +X move at
  P's fire tick - the same "two moves per period" problem; the lead is open, not solved.

## 05:17 NEW: race-free inchworm with a same-row rod (`rodq_inchworm.py`, 20/20 same final state)
- [P, Q] with a rod R one cell ahead of Q's landing cell (NOT carried by P): P pulsed at 0
  pushes Q onto R's back; Q is rod-held. At tau 2 P's arm is still retracting: in 9/20 runs Q
  extends at 2, in 11/20 the extension fails and Q (angry, rod-held) retries at 3. B pushes
  {S, R} (+1) at 6, Q retracts at 7 and pulls P. All 20 runs end in the same state, every block
  +1. So the tau-2 race that killed the smallest closure (05:07) is avoidable: hold Q with an
  independent same-row rod instead of firing it with a carried observer.
- This source type is monotone (R moves +1 once per period) but was missing from the search
  (rods only in side rows; same-row rods were dismissed because a CARRIED rod rides with Q).
  Added to tools/pl2_ugame.py: same-row rod behind a piston's back (P: column x-1, Q: x+1),
  ext (p, 2), ret (R, L(1 - fx) + 1), and the checker accepts a blocked extension of a rod-held
  puller if the blocking arm is gone one tick later (retry). PL3 sanity unchanged.
- v14 running: seed Q nmax 9 (grid 3) and one-injected-move nmax 7, L = 6..12.

## 05:31 v14/v15 (same-row rod source) results
- Plain seed Q nmax 9 (grid 3), L = 6..9 complete: 0 closed designs (L = 10..12 partial, 0).
- One injected move, nmax 7, L = 6..12 complete: 123-430 closures per L, 0 pass the snapshot
  check. The ones using the new source are two interlocked inchworms in ONE row: [P, Q] with Q
  held by rod R, [P', Q'] with Q' fired by observer O; P' pushes R (push2), P pushes O (push2),
  and a side-row rod R3 holds both P and P' (only R3's +1 injected). All fail by occupancy: the
  rigid u values put two blocks of the shared row in one cell. Two-inchworm rows with the
  partner's source as push2 cargo are a structural lead (mutual supply, fan-out 2 from R3).
- --seed rodq nmax 9 (grid 5) L = 9: 0; other L running at the deadline.
