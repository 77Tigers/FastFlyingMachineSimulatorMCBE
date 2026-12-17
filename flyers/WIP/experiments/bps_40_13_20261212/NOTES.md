# 40/13 bps (3.333 bps plus 1 rt per cycle), branch bps-40-13

**2026-12-17: 40/13 bps is at PL18 now**, built by the graph constructor: [bank/pl18/ring13_40_13](../../../bank/pl18/ring13_40_13.flyer), [notes](../graph_constructor_20261216/NOTES.md).

Task (user, 2026-12-12): a 40/13 bps flyer = 4 blocks per 13 rt (1 sim tick = 1 rt, a slot = 2 rt).  Discuss the
approach first; the user reviews the plan.  The user's reading is the **literal** one: a 13 rt period with events on
odd ticks.  Same speed with even ticks only: 8 moves in 13 slots (26 rt).

## 22:24 (12-12) Odd ticks exist: release latency is 1 rt

Power arrives 2 rt after its source starts moving (the source is moving for one tick, then supplies power), but it
goes away after 1 rt (a moving source powers nothing).  A piston already extended (state 2) whose power source starts
moving at tick t retracts at t+1.  `oddtick.py` builds the test (held sticky P, its redstone block pushed away at tick
0); `target/release/fastflyer-research trace oddtick.flyer 0 2` shows `Tick 1 · retract @ (0, 0, 0)`.  A sticky that
extended in the same slot cannot use this (it is still in state 1 at t+1, so it retracts at t+2, as in all our
designs): the piston must be held for >= 1 tick first, so it is frozen >= 5 rt (extend t, finish, held, retract,
finish) instead of 4.  Every other causal step (redstone block arrives, observer pulses, piston retracts after its own
extension) costs 2 rt, so a cycle has an odd period only through an odd number of such releases.

## 22:24 Slot reading closes at slot level: 13-slot towers

New tool `tools/rigid_slots.py WORD SHIFTS` (rigid pistons only, any period; a piston fires at every slot its power is
on, so one piston may fire several times per period; see its docstring).  Calibration: `mmmmww` with all 6 rotations
gives 4 pistons per body (the known 3.333 tower floor).

| word (13 slots, 8 moves) | bodies | max pistons per body |
|---|---|---|
| `mmmmwwmmmmwww` | all 13 rotations | 4 (52 pistons, each fires twice: gaps 6 and 7 slots) |
| `mmmwwmmmwwmmw` | all 13 rotations | 5 |
| `mmwmmwmmwmmww` | all 13 rotations | 8 (rigid only; mmwmmw needs hoppers) |
| any of them | shifts {0,2,..,12}, {0..6}, {0,3,6,9} | some move has no option |

The 13-slot tower ring is the 3.333 tower ring in which every body takes one extra rest per period, body r at slot
r+12: the delay runs round the ring.  It closes, but with the same 4 pistons per body as 3.333: the extra slot is
wasted.  Slot level only (no geometry, no glue).

## 22:24 Expected speed / PL trade-off

Let u = moves per slot of every block (v = 5u bps).  A piston firing is frozen 2 slots (4 rt: extend, finish,
retract, finish) and moves with the flyer otherwise, so it fires at most (1-u)/2 times per slot; each body needs u
fires per slot.  So pistons per body

    p >= 2u/(1-u) = 2v/(5-v)        (= k for the N_k speeds v = 5k/(k+2))

Each action moves one body, every block moves u of the time, so the average action load = all blocks / bodies (the
hill climb's "4 + non-piston cells per body" is the u = 2/3 case).  The bank's frontier fits PL ~ 4p (cells ~ 3 per
piston: power + glue): 2.5 bps PL8 (p 2), 3.0 PL12 (3), 3.333 PL15 (4), 3.75 PL26 (6), 4.0 PL34 (8), 4.09 PL37 (9).

    continuous:  PL ~ 8v/(5-v)     <=>  v ~ 5 PL/(PL+8)
    steps:       PL ~ 4 ceil(2v/(5-v))   (every piston fires a whole number of times per period)

| v | 2v/(5-v) | continuous PL | step PL | bank |
|---|---|---|---|---|
| 2.5 | 2 | 8 | 8 | 8 |
| 30/11 = 2.727 | 2.4 | 9.6 | 12 | - |
| 3.0 | 3 | 12 | 12 | 12 |
| 40/13 = 3.077 | 3.2 | 12.8 | 16 | - |
| 3.333 | 4 | 16 | 16 | 15 |

The fraction only pays if pistons can pool their slack across periods.  In one 13-slot period a piston rests 5 slots
and so fires at most twice (4 slots), with 1 slot left over: p >= 8/2 = 4, the 3.333 value (this is what the tower
ring above shows).  p = 3.2 needs pistons that fire 5 times in 26 slots (10 rest slots, none spare), i.e. a 26-slot
(52 rt) pattern per piston, with hoppers whose rests do not follow their carriers' words.  The literal 13 rt reading
has the same bound: a 13 rt period with 4 moves leaves 5 rt of rest, one fire (4 rt) plus 1 rt; held pistons for the
release cost at least 1 more rt.  Predictions: 40/13 at PL13 if the slack is pooled, otherwise no better than
3.333's PL15; 30/11 (2.72 bps) at PL10 if pooled, otherwise PL12 like 3.0.  By the continuous law the best speeds
are about 3.10 at PL13, 3.18 at PL14, 2.78 at PL10.

## 22:33 Slack and ring closure (correction: idle time is not pure loss)

The piston bound above is only one of the two things that set PL; the other is closing the ring, and the 3.333
records are closure-limited: the hill climb had local PL12-14 witnesses (`round5/local_witness_pl13.fixture`,
`round7/two_plane.fixture`, `ext_a` towers PL10-12) but no closed ring below PL15 ("max sum(t) = -3 vs -2 required").

Closure law: going round a ring, the phase lags (slots) add to whole periods and the X offsets of successors behind
predecessors add to the blocks moved meanwhile, so  sum t_i = -u * sum lag_i  (u = moves per slot).  The hill climb's
cheap links are lag 1 with t <= -1 (`round1/SUMMARY.md`), giving sum t = -N where the timing needs -uN: too far
behind in X (6-ring -6 vs -4).  Cheap links close only if some links take an extra slot of lag at the same X offset
(an "idle" slot at that link: lag 2, t = -1).  With N cheap links and k idle slots per winding, closure needs
k/N = (1-u)/u: 1/2 at 3.333, 5/8 at 40/13, 2/3 at 3.0, 1 at 2.5.  So slack does not relax the equation; it raises the
share of lag-2 links the ring must have (3.333: 4-ring with lags 1,2,1,2; 40/13: 8-ring with five lag-2 links).  It
helps exactly if lag-2 links are cheap; nobody has catalogued them (the hill climb's link search was lag 1 only).
Rigid-only slot check (`tools/rigid_slots.py`): towers 4-ring lags 1,2,1,2 (shifts 0,1,3,4) leave 4 of 16 moves
without a rigid option; 13-slot towers 8-rings (shifts 0,2,4,5,7,9,10,12 and two others) leave 3 of 64; hoppers not
modelled.

## 22:50 Tick-level schedules: `tools/rigid_ticks.py`

Same model as rigid_slots but per tick (1 rt), any period (odd too), with the simulator's piston state machine, so
holds and odd-tick releases come out by themselves; `--pairs` lets a piston have two sources (one turns it on, the
other holds it and releases it).  Calibration: 3.333 towers `m.m.m.m.....` x 6 (shifts 0,2,..,10) -> 4 pistons per
body, all pulls (host h pulls h+4, h+6, h+8, h+10 at tick h+10 from one redstone block).

Literal 40/13 towers `m.m.m.m......` (moves at 0,2,4,6 of 13 ticks):
- all 13 residues: 4 per body, single sources only (no releases: chains of 2-rt steps wrap round the odd period,
  so the flyer is two interleaved even-tick strands; every causal cycle spans 2 periods = 26 rt);
- **6 bodies, shifts 0,2,4,6,8,10 (the 3.333 ring's set) with --pairs: 4 per body**, all pulls; three stickies near
  the wrap (host 2 -> body 0, host 4 -> bodies 0 and 2) need two sources: one source extends the sticky, a second
  one holds it and its departure releases it one tick later.  Without --pairs two moves have no option.  So the
  extra rt costs nothing in pistons; it is paid by three two-source stickies at the place where the ring wraps
  (lag 3 rt there instead of 2);
- 7 bodies (shifts 0,2,..,12): 5 per body; 3 or 4 bodies: no rigid option for some moves (the 3.333 3-body set
  {0,4,8} has none either: real 3-body flyers use hoppers, which this tool does not model).
Power rule found on the way: a rising power edge at t needs some body to have started a move at t-2 (redstone
arrival, observer pulse, or the host itself settling), so pushes and extensions inherit the parity of the moves
2 rt earlier; only releases (falling edges, 1 rt) change parity.

Why the race rings (N4 four_push_ring, nk_lat_n4) cannot simply be slowed: a race-ring body's cycle is its lag to
the next body + 8 (the next body's 3rd and 4th moves carry the spent pushers back), so a 13-tick cycle needs every
lag 5 or 7, and 3 lags per winding cannot sum to 13 (and 12 cannot sum to 52).

## 22:58 Hoppers at tick level: `tools/hopper_ticks.py`; the literal reading has the same rider floor as 3.333

`tools/rigid_ticks.py` now also checks lanes (a piston and its victim's contact share an X lane and may never hit,
shove or drag each other).  With lanes, rigid-only rings fail at 12 ticks too (towers: middle moves), as design_sat
found ("N4 rigid needs riders").  New `tools/hopper_ticks.py`: tick-level closure with hopping pistons (the
simulator's state machine, holds and releases, one carrier per hopper move, lanes, drags) and the rider floor.
Calibration at 12 ticks: mmwmmw classes `m.m...m.m...` x {0,2,4} floor **4** (the push-then-pull ideal); towers
x 6 floor 6.

Literal 13 rt results:
- `m.m...m.m....` (gaps 2,4,2,5) at all 13 residues: floor **4**, single sources only (no releases needed);
- same word at shifts {0,1,4,5,9} (two pairs one tick apart): floor 5 (first config found by `scan13.py 5 --words
  2425` within 5 s; 3- and 4-body sets of any word: none close, with or without holds);
- towers `m.m.m.m......` at all 13 residues: floor 6 (= 3.333 towers); at {0,2,..,10}: body 0's first two moves
  have no option even with holds.

Why the floor cannot drop below 4 in the literal reading: a piston is frozen 4 rt per fire and moves 4 x 2 rt, so
in 13 rt it fires once (1 rt spare); 4 moves per body need 4 fires, 4 pistons per body, each riding 4 times per
period: average riders per move = 4, exactly as at 3.333.  The spare rt shows up only as choice: a hopper has 5
possible move schedules per fire instead of 1 (carrier choice, closure), so any PL gain has to come from cells.
The 13-residue `m.m...m.m....` ring is the push-then-pull 12-ring (bank/pl19/push_pull_mmwmmw_tight12, lag 2 rt
per link) with one more link; for neighbours up to ~5 links apart the relative motion is the 3.333 one with one
extra tick of joint rest.  Next: build it from the tight12 link geometry.

## 23:51 (12-12) FIRST LITERAL 40/13 FLYER: 26-body ring, 80/80 at PL42 (banked `bank/pl42/ring26_40_13_obs.flyer`)

3077 blocks in 10,000 ticks in all 80 cases (= 4 per 13 rt exactly), fails at PL41.  Model and simulator agree block
for block for 27+ ticks from every start tick.  How it was found:

1. **Start files mid-cycle.** With only 2 rt causal steps (no releases) a 13 rt orbit has two strands (even / odd
   ticks), and at every tick some bodies are mid-move.  The flyer format stores moving blocks, piston states 1-3 and
   each piston's moved-block list, so the start file is simply the orbit's state at tick g (user: pistons may be
   placed at any stage).  New `tools/ticktime.py` (spacetime.py per tick, any period): its `to_flyer(g)` writes
   those states.  Validation (`from_slots.py`): the banked PL19 tight12 ring converted to ticks checks clean and its
   start files at all 12 ticks, odd ones mid-move, fly 200 blocks / 600 ticks.
2. **Ring.** Bodies of the word m.m...m.m.... at lag 2 rt: 26 bodies (26 x 2 rt = 4 periods; even count for
   slime / honey), rot180-symmetric (body i+13 = image of i, same timing, other material), tight12 link geometry:
   side A of 6 bodies, corner, side B of 7, corner, images (`ring13.py`).
3. **Where the extra rt bites (ring-local hopper_ticks, `lagscan.py`, new `--near`):** the run after the 5-tick
   gap has its pair's quiet tick right before it, so pistons carried in at f-2 by the successor would arrive at f-3
   and fire one tick early.  With carriers and power from ring neighbours only, the ONLY closing word / lag (of all
   14 words x lags 1-6) is m.m...m.m.... at lag 2 (floor 4), and it needs that run fired by **observers on the
   predecessor** (they pulse 2 rt after the predecessor's move at f-2); its pistons arrive early and sit unpowered.
   Template: contacts in P and Q, the predecessor's two observers in this body's core column facing lane L1, this
   body's redstone blocks in the outer column of lane L2 (adjacent to L2 only), L1 schedule f+4,6,8,10, L2 schedule
   f+4,7,9,11.
4. **Link offsets (closure law):** own-frame contact offsets sum to 16 over the ring (u x sum of lags = 4/13 x 52);
   straight links need t = 1 (t = 0 straight links lose the successor's L2 carry), so the corners take t = -1 / -2.
   Corner offsets (1,2) / (-2,0) (the tight12 corner (0,2) leaves no free column for the last side-A body's L2 RB).
5. **Model fix found by `compare13.py`:** a block that started moving at t-1 is immovable only until its pusher's
   finish action in tick t (random order), so it may be dragged by another mover in t; `ticktime.check` now flags it.
6. **Routing:** `spacetime_route.py` (now period-generic, tie lists, `force`), candidates in 5-body local designs
   (`route13.py cand`), carriers-only phase 1, then one body type per short run with earlier ones forced and local
   repairs (`seq13.py`); every solve < 5 s.  Not minimised for load yet (bodies 23-36 cells + 3-8 riders).
Exact recurrence (`verify --period 13`) fails only on bookkeeping: a carried piston touched by two bodies that move
on the same tick is listed under either pusher (random order); positions, states and distance repeat.
Rebuild (in this folder, every python run < 5 s; work/ is scratch output):
```bash
export CORNERS=1,2,-2,0; P=1,1,1,1,1,-1,1,1,1,1,1,1,-2
bash cands13.sh 6 $P                                   # candidates per body + coverage
OWNR=2 TRANS=1 python route13.py route 6 $P            # phase 1 (carriers only)
python seq13.py 6 $P X11,X12:3/X0/X5,X6/X1/X4/X2/X3/X7/X10/X8/X9   # one type per run, local repairs
python assemble13.py 6 $P work/full_v2.pkl             # check (0 errors) + loads
python route13.py fly work/full_v2.pkl 42              # every start tick 0..12: 200 blocks / 650 ticks
python compare13.py work/full_v2.pkl 0 27 60           # model vs simulator per tick
```

## 00:15 (12-13) Load cut to PL39 (banked `bank/pl39/ring26_40_13_obs39.flyer`, 80/80, fails at 38)

`spacetime_route` `maxload` now also takes `{body: cap}`; `route13.py` PHASE=3 with `CAP=L` caps the bodies routed in
that run, and an undone body may always take its old cells back (they may lie outside the phase-2 radius, so before
this a plain re-route of one type was infeasible).  The router's rider count ignores pistons chained behind riders,
so both rip scripts tighten the cap until the real `ticktime.loads` drops.
- `rip13.py`: re-route the heaviest type alone / with a ring neighbour: 42 -> 41 (X0), then stuck.
- `rip13b.py`: undo the heaviest type AND its spatial neighbour types (yz contact), route it first under a tight cap,
  then put the neighbours back under the old max - 1: X0 41 -> 34 (with X1, X12); X5, X7, X12 stuck at 39.
Loads per type now 34 31 32 34 39 31 39 34 37 31 37 39 (X0..X12, max over move ticks).

Why ~39 and not ~19 (tight12): riders per move are the same (3-8, mean 4, the floor argument above); the gap is
cells: tight12 212 blocks / 12 bodies (~14 non-piston cells), this ring 844 / 26 (~28).  Per body the template fixes
6 cells (2 contacts, 2 RBs, 2 observers) and phase 1 needs 6 carrier cells; a free rectilinear tree joining them is
~14 glue (MST estimate), i.e. ~18 cells, PL ~24 = floor of this template.  The router adds 17-30 cells because
bodies interleave (X0 shares its yz columns with X25), every glue cell must avoid same-material contact, idle
pistons and neighbours' swept cells, and types were routed one at a time with earlier ones frozen.  The observer
firing (needed only for the odd 13 rt) and the RBs' outer column spread each body.

Next (proposed to the user): the slot reading, 8 moves in 13 slots (26 rt), even ticks only: `mmmmwwmmmmwww` x 13
rotations closes at slot level with 4 pistons per body (the 3.333 tower ring plus one rest per period), 13 bodies,
no observers, ordinary start files, existing slot tools; estimate PL ~18-22.

## 01:30 (12-13) Step 1 of the PL12 plan: what the PL15 3.333 record (bank/pl15/mixed_screw_pl15) is

User (12-13): we already have 3.333 at PL15, the goal is 40/13 at PL12 - start from PL15.  `hoptrace` over 4
periods (`work/ht_pl15.txt`, `HOP_POS=1 target/release/hoptrace FLYER 48 0 12`):
- **All 20 bodies have the tower word mmmmww** at three phases (`mmmmww` x8, `mmwwmm` x6, `wwmmmm` x6): a 6-body
  back ring B0..B5 plus 3- and 4-level towers over B1, B2, B4, B5.  Body cells 6-11 glue + 1-3 RB (192 glue+RB /
  20 bodies = 9.6 per body).
- **80 pistons = 4 per body** (68 hoppers, 12 rigid stickies), 80 loaded actions per 6 slots = 4 per body.
- **Zero idle**: in all 1920 piston-slots every piston is firing (extend / retract) or riding a body that moves in
  that slot; none ever rides a resting body or sits still.  So the bound p >= 2u/(1-u) = 4 is met with equality.
- **Firing drifts between periods**: 61 of 80 pistons fire once in each of the 4 periods, the others 2,0,1,1 /
  1,2,1,0 / ... (random order decides which ready hopper fires); positions repeat every period, roles do not.
- Loads 12-15 everywhere (cells + 3-6 hopper riders); average action load = 282 blocks / 20 bodies = 14.1.

What this means for 40/13 (slot reading, 8 moves in 13 slots, u = 8/13): pistons ride 8 of 13 slots, so 5 slots
are left per period: 2 fires + 1 spare slot.  p = 3.2 needs the spare slots pooled: a piston fires 5 times in 26
slots (2 or 3 per period, like PL15's drift), still never idle.  PL15's mechanism - free hoppers that ride
whichever body is moving and fire when powered - is the pooling mechanism; what is new is that the drift has to be
systematic (every piston 2,3,2,3,...) instead of occasional.  Estimate with PL15's cells per piston: 9.6 x 3.2/4 =
7.7 cells + 3.2 riders per move = 10.9 average, PL12 if the maximum stays within ~1 of it.
Next: slot-level model with pistons that fire several times per period (26 slots), words mmmmwwmmmmwww at chosen
rotations: does a zero-idle schedule with 16 pistons per 5 bodies exist, and how flat are its riders?

## 01:43 (12-13) Timing check: pooled 40/13 schedules exist at the bound (`tools/pool_slots.py`)

New `tools/pool_slots.py`: slot model of `slot_closure` (race push only with the pusher riding its victim, as
PL15 does; the carrier into a fire slot rests then unless it is that push's victim; one offset per piston and
victim), but the cycle is two copies of the word (26 slots) and a piston may fire any number of times.
- Calibration: `mmmmww 0,2,4 --pistons 12 --reps 1` -> 4 pistons per body, max riders 4 (PL15's floor); 11
  pistons infeasible.
- **40/13, `mmmmwwmmmmwww` at shifts 0,3,4,8,12 (5 bodies), 16 pistons = 3.2 per body: OPTIMAL, max riders 4**
  (average 3.2), every piston fires exactly 5 times in 26 slots, zero idle piston-slots.  15 pistons: INFEASIBLE.
  Shifts 0,2,4,6,8 / 0,3,6,9,12 / 0,2,5,7,10 / 0,1,2,3,4: feasible at 16 (riders 6 within 4 s).
- **Catch: geometry.** The solver's pistons hop between carriers almost every slot: 162 distinct (piston,
  carrier, offset) contacts, ~33 per body (PL15 bodies have a few pickups each).  With `--carriers 2` or 3 (each
  piston on <= K bodies, one offset each) CP-SAT decides nothing within 4.5 s.  Hand analysis:
  - K = 1 is a rigid piston: it must ride every move of its host, so it fires only in the host's rests, 4 per 26
    slots: p = 4, no gain.  Pooling needs pistons on >= 2 carriers.
  - K = 2, host A + helper B: A rests in blocks 2,3,2,3 (10 slots); the piston fires once in each 2-rest, once
    in each 3-rest (+1 slot riding B), and its 5th fire is a race push on A itself (A's own move), after which it
    is 2 behind A and must ride B through those 2 spare slots before returning: each piston needs 2 pickups.
  - No 13-fold symmetric design can pool: with all 13 timings equally represented the piston count is a
    multiple of 13 per 13 bodies (3 per body is too few, 4 is no gain).  Pooled designs use 5k bodies at
    unequal timings (5, 10, 20, ...).
- Floor from timing: load >= cells + 4 riders, so PL12 needs <= 8 cells per body on the heaviest move.
Next: the K = 2 host/helper pattern by hand (which pairs A, B make the spare slots line up), then pool_slots with
that structure fixed so the solver only places fires.

## 02:20 (12-13) General case: N_k plus e rt per cycle (user asked for the maths, no flyers)

Slot = 2 rt, u = moves per slot, v = 5u bps.  A fire freezes a piston 2 slots (4 rt); it must ride u of the time,
so it fires at most (1-u)/2 per slot and **p = 2u/(1-u) = 2v/(5-v)** pistons per body (average riders = p when
nothing idles).  N_k (k moves, 2 rests): p = k.  N_k plus e rt per cycle: v = 10k/(2k+4+e), **p = 4k/(4+e)**:
each cycle gives a piston 4 rt of free time (one fire) plus e spare; pooled, the spare is e/4 extra fires per
cycle, so the pool spans 4/gcd(4,e) cycles and the body count is a multiple of the denominator of p.
Checks: N5 + 1 rt = 3.333 = N4 (p = 4), N3 + 2 rt = 2.5 = N2 (p = 2), N_k + 4 rt: p = k/2 (2 fires per cycle).
`pool_cases.py` (constant-lag chains 0, d, 2d, ..; one < 5 s solve per lag), riders = max riders per move:
| case | word (slots) | v | p | bodies / pistons | result | one piston fewer |
|---|---|---|---|---|---|---|
| N2 + 1 rt | mmwwmmwww | 20/9 = 2.22 | 1.6 | 5 / 8 | riders 2 at lags 1, 2, 3 | infeasible |
| N3 + 1 rt | mmmwwmmmwww | 30/11 = 2.73 | 2.4 | 5 / 12 | riders 4 at lags 1-4 (bound 3, open) | infeasible |
| N4 + 1 rt | mmmmwwmmmmwww | 40/13 = 3.08 | 3.2 | 5 / 16 | riders 4 at lag 4 (others 6) | infeasible |
| N2 + 2 rt | mmwww | 2.0 | 4/3 | 3 / 4 | riders 2 at lag 2 | infeasible |
| N4 + 2 rt | mmmmwww | 20/7 = 2.86 | 8/3 | 3 / 8 | riders 4 at lag 2 | infeasible |
Smallest picture (mmwww, bodies at 0,2,4, 4 pistons each firing 3 times in 10 slots, never idle): see
`python tools/pool_slots.py mmwww 0,2,4 --pistons 4 -v`.  Pooling turns the PL frontier's integer-p staircase
(PL ~ 4 ceil(p)) into the continuous curve PL ~ 4p = 8v/(5-v).

## 02:33 (12-13) Anatomy of the pooled schedules (`pool_flow.py`, `pool_runs.py`)

Every move is one of: K kick (push by a piston carried in on another body, which rests at the fire slot), D double
fire (push by a piston that fired the slot before and kicks again from where it stands), R race push (push by a
piston riding the victim, the slot after the victim's previous move), S pull.  The first move of a run can only be
K / D (the victim rested before); the others only R / S.
- 40/13 relay (shifts 0,4,8,12,3, 16 pistons, riders 4): **every run = K or D + 3 R, no pulls** (60 R, 14 K, 6 D).
  Every kick comes from the ring predecessor 4 -> 0 -> 1 -> 2 -> 3 -> 4 (K: a rider of the predecessor, which has
  just stopped; D: a piston that just race-pushed the predecessor).  Grid (K/D/R per move, . = rest):
```
      01234567890123456789012345
body 0 KRRR..DRRR...KRRR..DRRR...
body 1 R...KRRR..DRRR...KRRR..DRR
body 2 .DRRR...KRRR..KRRR...KRRR.
body 3 RRR..KRRR...KRRR..KRRR...K
body 4 ...KRRR..DRRR...KRRR..KRRR
```
- 30/11 relay (0,3,6,9,1, 12 pistons): every run = K/D + 2 R, no pulls (40 R, 20 K/D).
- The real PL15 flyer (hoptrace): 186 R, 74 K, 46 pulls, 0 D: race pushes already carry most of the record.
- The unpooled 3.333 model (mmmmww 0,2,4) also uses D, so D is a general trick, not the pooling itself.  The
  pooling is visible as riders: pistons leave a body for its long (www) rest on the moving successor, average
  riders 3.2 instead of 4.

## 02:51 (12-13) Correction: double fires (D) are impossible; model fixed

User: "double fire?? that sounds crazy" - right.  A piston that fires at f (pushing V) and again at f+2 (pushing
W) never moves, so W's contact must be in its front cell at f+2.  If W rested at f+1 (D starts W's run, as in
every D found), W's contact was already there at f, where V's contact / the arm is: two blocks in one cell.  If W
moved in at f+1 instead, it enters the cell the retracting arm is leaving (and the move at f+2 is then a race push
without a riding pusher).  pool_slots had no cell model, so it allowed it.  Now forbidden (`--double` restores it).
Rechecked (one < 5 s solve each):
- 3.333 calibration unchanged (mmmmww 0,2,4: 12 pistons, riders 4).
- N2 + 1 rt (mmwwmmwww, 5 bodies, 8 pistons = bound 1.6): still OPTIMAL, riders 2 (lags 1, 2; uses pulls), so
  pooling itself does not need D.
- 2.0 bps (mmwww): 3 bodies need 5 pistons now, but **6 bodies / 8 pistons = 4/3 (bound): riders 2**.
- 30/11 (5 bodies): 13 pistons riders 3 (lags 1, 3); 12 (bound) not decided in 5 s.
- 40/13 (5 bodies): 17 pistons riders 4 (lag 4); **16 (bound) undecided in 4.5 s at lags 2-6**, infeasible at 1.
- 20/7 (mmmmwww, 3 bodies, 8 pistons = bound): riders 5 (was 4 with D).
The anatomy section above (K / D / R grids) is from the D-allowed model: read every D there as invalid.

## 03:12 (12-13) Lanes kill pooling: every piston has one victim, so pistons per body = ceil(2u/(1-u))

User asked for real layouts with piston sharing.  Geometry first: every move is +x, so every block keeps its
(y, z) forever and blocks in one lane never pass each other.  A pusher pushes the next block ahead in its lane
(a sticky puller the block two behind its face), and that block is the same block for the flyer's whole life, so
**every piston has exactly one victim body** (barring push chains, where one action moves two bodies and their
loads add).  Checked on the bank with hoptrace: mixed_screw_pl15 80/80 pistons, tight12 48/48, four_segment_ring
8/8, human_hopping_pistons_uneven 4/4 have a single victim.
Consequence: body V's u moves per slot come from its own pistons, each firing <= (1-u)/2 per slot, so V needs an
integer n_V >= 2u/(1-u) of them: **p = ceil(2u/(1-u))**, 4 at 40/13 (as at 3.333), 3 at 30/11, 2 at N2 + 1 rt.  The
pool_slots schedules at 3.2 / 2.4 / 1.6 use pistons with several victims and cannot be built; the "pooling turns
the staircase into a curve" claim above is wrong - the PL staircase PL ~ 4 ceil(p) stands, and the extra rt of
40/13 buys only slack (2 idle slots per piston per 26), not pistons or average riders (still 4 per move).
What sharing does exist is carrier sharing (hoppers sliding on and off other bodies' glue), as in PL15.
New `tools/lane_pool.py` (single victim, gap to the contact, adhesion-only rides, finite carrier rods):
- 40/13 `mmmmwwmmmmwww 0,2,4,6,8 --pistons 20 --reps 1`: OPTIMAL, max riders 6, **20 rod cells = one glue cell of
  one helper body per piston** (each piston: its victim's contact + one helper cell at a fixed relative x, it
  slides on and off it); shifts 0,4,8,12,3 and 0,1,2,3,4 infeasible.  (span 2, < 5 s.)
- 3.333 calibration (mmmmww 0,2,4, 12 pistons): riders 6, rods 12; N3 (mmmww) needs all 5 rotations.
So 40/13 at PL12 needs the 3.333 frontier itself beaten (~8 cells + 4 riders per body): the delay alone does not do
it.

## Carry graphs (2026-12-13)

`tools/carry_graph.py` + `build_carry_library.py` -> `carry_library.html` (artifact "Carry graphs"): node = glue
body, arrow carrier -> owner weighted by piston-slots per cycle, ring drawn as a circle (longest push cycle,
heaviest first), trees hung outward.  Readings:
- screw6_pl18 and nk_lat_n4 already ARE the flat-4 graph (self 6, next 10, riders 4 on every body); the flat-4
  proposal is screw6 on 3 bodies, not a new idea.
- mixed_screw_pl15: back ring A C E B D F (self 3, next 9); towers hang off C and D, which carry 6.25 riders per
  move while A, B, E, F carry 3 and the tower tips 1.5: the PL15 win is uneven riders, not flat ones.
- push_pull_mmwmmw_tight12: 12-ring, every edge mixed (push + pull pistons), riders 3.8-4.2.
- ring26_40_13_obs39: one 26-cycle of ~19 piston-slot edges plus short back edges; riders 3.2-4.6.
- (v2) No piston both pushes and pulls its owner in any picked flyer, so push and pull carry edges are drawn
  separately.  Picks now by interest: mixed_screw_pl15, human_tm_smol_3bps, mmwmw_two_pulls, ring26, n6 3.75,
  exclusive_roles_3bps, human_3bps_original, tight12, screw6, flat-4.  Pulled-only rear plates already exist:
  mmwmw_two_pulls F (riders 0, pulled twice), exclusive_roles K (riders 0.25, pulled 3 times).
  hoptrace labels break past ~190 bodies (u8 wrap), so long chains like nk_link_n3 are not drawn.
- (v3) Node number = heaviest move of the body (cells + every block riding it).  Its maximum equals the banked
  PL on all 9 picks, so the graph shows where the PL is set and where there is slack (e.g. tm_smol: 9 bodies
  at 12, L M at 9; PL15: back ring all at 15, tower tips 12-13).  Self loops and the flat-4 card dropped.
- (v4) Added tm_7pl, twin_screw tailplate, wmwmmm_screw6, ab_push_pull_9body, mv4_symmetric_easy_compact and one
  N_k flyer per class (k=2 link, k=3 link (80 bodies), k=4 nu chains, k=5 square, k=6 lat, k=10 latbig, k=14
  terrace).  Max load = banked PL on all 19 (mv4 drifts: needs a 200+400 tick window to reach 43).  hoptrace
  labels bodies past 'z' as U+0100+rank now, so any body count parses.  The N_k square/latbig/terrace graphs
  are single push rings with every body at the same load: the constructor's flat-load design is visible.
- (v5) CORRECTION: the v3/v4 arrow number was "pistons ever carried", which counts a piston on every body it rides
  (spotted on human_3bps_original: M showed 3 + 1 for 3 pistons, the 1 being a stray ride on F, 0.08 slots per
  cycle, never followed by a push).  Arrows are now pushes / pulls per cycle credited to the body that last brought
  the piston; incoming totals equal the body's moves on all 19 flyers (except tm_7pl A, which makes one of its 2
  moves as a passenger of B).  Changed graphs: tm_7pl, ring26, human_3bps_original, tight12, wmwmmm, ab9, mv4.
  ring26 is a single 26-cycle, 4 pushes + 4 pulls per arrow pair; mv4 is mainly a 6-ring (1.5-1.8 of 2 moves)
  with the rest arriving from the body two back.  Carries that never lead to a push are only in the tables.
- (v5 fix) mmwmw_two_pulls F is NOT pulled-only: 2 pulls + 1 push per cycle (v2 above is wrong).

### What the graph predicts (2026-12-13 22:09, `graph_predicts_pl.py`)

- Fractional arrows = a piston touching two bodies that both move in that slot; update order picks one.
  wmwmmm_screw6 (4800 ticks): 6 of the 24 pushes/pulls per cycle have exactly two possible bringers, each
  48-53 %, so an equal split is right.  mv4: all 12 have two possible bringers but 75-90 % / 10-25 %, so an equal
  split would be wrong there; use long averages.  n04's fractions are start-up only (gone after 200 ticks).
  Not yet applied to the page.
- PL >= blocks / bodies (each move carries blocks/bodies on average).  73 steady bank flyers: no violation, PL is
  median 1.11x, quartiles 1.03-1.25x, worst 1.53x.  PL from blocks/bodies alone: 9 % median leave-one-out error.
- PL from graph features only (bodies, neighbours, pushes, pulls): 23 % median error, 69 % at the 90th
  percentile; plus speed 20 % / 46 %.  Families leak between folds, so a new design will do worse.  The missing
  number is glue cells per body.
- Neighbours per body: every bank flyer at PL <= 19 averages <= 2.8; every one averaging >= 3.7 is PL >= 34.
- mixed_screw_pl15: 13.6 blocks per body (7.3 glue, 4 pistons, 2.3 other).  Perfect balancing only gives PL14;
  PL12 at 3.33 needs <= 12, i.e. at most 8 glue + power per body next to 4 pistons (now 9.6).
- Arrow numbers, decided simpler (2026-12-13 22:23): no equal split and no per-flyer exception.  One rule, the
  average over many cycles: `carry(path, 200, 400)`, and if any arrow is not whole `carry(path, 200, 6000)`, shown
  to one decimal.  wmwmmm gives 0.48-0.52 (exactly 1/2: one piston against one in a uniform shuffle), mv4
  0.30-0.38 / 1.62-1.70, n04 and tm_smol all whole.
  mv4 exactly: a finite Markov chain, but 999 cycles gave 999 distinct whole states (per body's four pistons
  10-76 states, so up to 28^2 76^2 10^2 = 4.5e8 combinations), and chunk borders shift the odds.  Not worth it.
- CORRECTION (2026-12-13 22:59): every mv4 arrow number above is wrong.  mv4's bodies move every 3 ticks, and hoptrace kept only
  one event per block per 2-tick slot, losing ~6 % of them.  `HOP_SLOT=1` (now used by carry_graph.py) fixes it:
  mv4 is 1.3-1.4 from the neighbour and 0.6-0.7 from the body two back.  The other 18 graphs are unchanged.
- The same graph is now a tab in the 3D viewer (branch `graph-tab`, 628ac2c, not pushed; `viewer/graph/`).  It reads
  the moves from the saved state of each tick, so it needs no trace.  130/130 bank flyers on that branch give a
  steady cycle, and max load = folder PL on 129 (pl10/human_observer_hop reaches 9 in the window).
