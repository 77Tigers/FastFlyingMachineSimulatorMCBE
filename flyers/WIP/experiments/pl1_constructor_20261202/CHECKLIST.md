# PL1 checklist (started 2026-12-02)

Work top to bottom inside each part, but jump between parts when one is blocked. Every ticked
box needs its evidence next to it: a Lean theorem name, a sim run (command + result), or a
`.flyer`. A paper argument is "done on paper" (`[p]`), not done.

Status marks: `[ ]` open, `[p]` paper only, `[x]` done with evidence, `[-]` dropped (say why).

Rules for timed sessions: `.claude/deadline` holds the end time (a Stop hook refuses to end the
turn before it). A finished item is not a stopping point: tick it, write one log line at the
bottom, take the next one.

## 0. Facts to pin down first (answers: [THEORY.md](THEORY.md) section 0) (read `src/sim.rs` / Lean model, no guessing)

- [x] 0.1 Exact life of a one-stage pulse on a sticky piston with a block in front: which tick
  it extends, finishes (state 1->2), retracts (state 3), and whether the block comes straight
  back. Same for a plain piston, and for "nothing in front".
- [x] 0.2 Exact hold: how many consecutive powered stages a drop needs, and at which tick the
  pushed block must be gone or immovable.
- [x] 0.3 Observer: pulses once per finished move (push and pull each count), powers only the
  cell it faces, pulse consumed at the next power stage. Confirm the delay from "observer move
  finishes" to "target piston extends".
- [x] 0.4 Permanent sources: a stationary redstone block or rod powers every adjacent piston
  except one facing it, every stage; a moving source powers nothing. What happens to a piston
  that is extended while its source moves away and back within one move?
- [x] 0.5 Hard power: observer -> solid block (smooth stone, terracotta, slime, honey) -> every
  adjacent piston not facing the block. Fan-out is at most 5. Slime/honey stick to neighbours,
  so at PL1 they are practically unmovable inside a machine; smooth stone is the clean choice.
- [x] 0.6 The angry-moving exception ("an angry piston that was moving during the clearing pass
  can ... act without power in that chunk"): when exactly can a piston act with no power? Is it
  reachable in a machine that stays in one chunk? This is the only power-free action in the
  rules.

## 1. Impossibility side: theory on paper first (results: [THEORY.md](THEORY.md) section 1)

Goal: find the obstruction if one exists, or learn exactly what a flyer must contain.

- [p] 1.1 **Cycle lemma.** One extend+retract cycle at PL1 does one of: push b and pull b back
  (net 0), push only (plain piston), pull only (sticky, nothing in front), or push b and pull a
  different block c (only with a hold). Write it from 0.1/0.2.
- [p] 1.2 **Net +X bound.** Every X-cycle contributes at most +1 to the total X displacement,
  so a machine of N blocks needs at least N X-cycles per +1 cell. Sideways cycles contribute 0.
- [p] 1.3 **Pulse tree.** With observers as the only power and no fan-out: every extension has
  exactly one parent pulse, and every cycle has at most 2 child pulses (the observers it
  moves). Over a period: (#cycles with 2 children) = (#cycles with 0 children) + (#extra hold
  stages). State it as an exact identity.
- [p] 1.4 **Shuttle structure.** Without a hold, a 2-child cycle is a shuttle: one observer out
  and back, nothing else moves, net 0. So all the useful (moving) cycles have at most 1 child
  and must be paid for by shuttles. Work out the forced geometry: piston p facing f, observer
  facing g perpendicular to f, targets at p+f+g and p+2f+g (two neighbouring cells). Facing
  along f is useless (p ignores a source in front of it).
- [p] 1.5 **Observer duty.** From 1.3: at least half of all cycles move an observer. Add fan-out
  (factor <= 5) and permanent sources as separate terms.
- [p] 1.6 **Carrying the power layer.** Each shuttle unit (sticky piston + observer) must also
  travel +1 per period, which costs at least 2 X-cycles (1.2), which cost pulses. Is the net
  pulse gain of a shuttle unit per period positive? If every unit costs more pulses to carry than
  it makes, that is the impossibility proof (for observer-only power). Compute it carefully,
  counting holds.
- [p] 1.7 Same budget with **smooth-stone fan-out**: one pulse fires up to 5 pistons, but the
  stone must be carried too. Does the budget become positive?
- [p] 1.8 Same budget with **redstone blocks / rods**: power is a function of geometry
  (adjacency), and a moving source is off. Each source move costs one cycle and changes power
  for up to 10 pistons. Budget?
- [p] 1.9 If 1.6-1.8 are all negative: formulate the impossibility theorem ("power per period <
  power needed per period") and go to part 2 to prove it. If any is positive: that design is
  the construction target in part 3.
- [p] 1.10 **Drops theorem, general strict case** (5-block case in Lean, THEORY 1.10, sticky and plain sideways
  pistons: `strict_no_advance`, `strict_no_advance2`; general open): several of each facing,
  Z pistons (extends the sticky-only lane argument in `movegame/README.md`).
- [p] 1.11 (done on paper: THEORY 1.15 observer, every order, any chunks; 1.16 redstone/rod in token-free runs, e.g. one chunk; open: redstone/rod across chunk borders, Lean) **Six-block lower bound**: rule out every 5-block real-sim PL1 flyer (P, Q, two
  opposite sideways pistons, one power source). Cases: power = observer (one pulse per own move;
  1.3 with one observer), redstone block, rod. A real theorem even if flyers exist.
- [x] 1.12 **Speed bound**: from 1.2 and the cycle length (>= 4 ticks per cycle per piston?),
  an upper bound on PL1 speed in terms of pistons per block. Intermediate result either way.
- [p] 1.13 **Every-order attack**: which interactions are order-sensitive at PL1 (two pistons
  touching the same block or cell in one tick)? Can the adversary always break a hold (drop)?
  If drops are necessary (1.10) and the adversary can break every drop, that is a proof for the
  every-order definition.

## 2. Lean

- [x] 2.1 Run-level pulse sum: sum `tick_pulses_le` over a window, counting finished moves
  instead of turns.
- [x] 2.2 Per tick: extensions in tick t <= pulses at the start of t (no rods, redstone or hard
  power), from `card_powered_le_pulses`. Then the version with fan-out (factor 5) and sources.
- [x] 2.3 Pulses at the start of t+1 <= observer moves finished in tick t (from
  `turn_new_pulse`). Together with 2.2: the pulse tree of 1.3 as a Lean inequality.
- [p] 2.4 (pieces in Lean: `turn_step1` one block one cell per move, `restPw` one extension per power event, `tick_spec` state order 0->1->2->3->0, `strict_no_advance` for the no-hold case; 1.15 step 3 adds: a piston is never powered from its front cell) Cycle lemma 1.1 in the real semantics (one piston, one pulse, nothing else touching
  its block). Hard part: excluding interference from other pistons; state it with that as a
  hypothesis first.
- [x] 2.5 Move game in Lean: define the relaxed game on finite configurations, prove the
  13-move witness by `decide`. With `pl1_five_blocks` this makes "5 is the movement minimum" a
  two-sided Lean statement.
- [x] 2.6 Drops necessary, sticky-only sideways case (the lane argument), on `Step1`.
  Done in the move game for the five blocks: `strict_no_advance` (`PL1/MoveStrict.lean`).
- [x] 2.7 Whatever survives from 1.6-1.13 (impossibility, six-block bound, speed bound).
- [p] 2.8 Commuting-turns theorem: if all piston turns in each tick commute, the run does not
  depend on the order. Needed to verify any flyer "under every order".
- [x] 2.9 Check what `Verify.lean` (or the PL2/PL12 verification files) already offer for
  verifying a concrete flyer, so a found flyer can be checked quickly.
  **Answer:** `Verify.lean` has the full every-oracle check (`allTicks` = every chunk order x every
  piston order, `closedB`/`progressB`/`startB` + `flies_of_check`, by `native_decide`, used by
  `Flyers/PL3.lean`). It enumerates permutations, so a machine with many pistons per chunk turn
  blows up (k! orders): that is what 2.8 would fix.

## 3. Construction side (results: [CONSTRUCTION.md](CONSTRUCTION.md))

Target: a self-powered PL1 flyer in the real sim, first for one order, then for every order.

- [x] 3.1 **Pulse schedule of the skeleton**: for each of the 13 moves + 4 holds, which piston,
  which tick, which cell an observer would have to face. Output a table (`skeleton/`).
- [ ] 3.2 **Power game model** (tool, `tools/`): the move game plus pulses (observer move ->
  token at its face cell, consumed next stage), the short-pulse and hold rules from 0.1/0.2,
  sources and fan-out. Used to check pinned designs, not to search blindly.
- [p] 3.3 (firing constraints from THEORY 1.15 in CONSTRUCTION.md: W must fire P at stage 32, O must fire SW for each W push) **Skeleton + one shuttle unit** placed so the shuttle's two targets are skeleton
  pistons. Check in the power game, then in the real sim with the remaining pulses injected.
  Measure: injected pulses per period (now 17).
- [ ] 3.4 (THEORY 1.20: fan-out cannot rescue a single emitter; useful only next to a second emitter) **Smooth-stone fan-out**: an observer facing a carried stone that touches 2-4 skeleton
  pistons. Same measurement.
- [p] 3.5 **Redstone-block skeleton**: replace O by a redstone block and list, for each step,
  which pistons it powers. Redesign the move order so adjacency changes give the needed
  extensions.
- [-] 3.6 **Two copies serving each other**: other offsets than (2 ticks, +2 X): other dt, Y/Z
  offsets, mirrored copies. Goal: both directions carried.
- [-] 3.7 **Ring of k copies** (like the N_k rings elsewhere in this repo): copy i feeds copy
  i+1 with a phase shift. Count pulses gained per copy.
- [p] 3.8 **Size estimate**: from 1.6-1.8, how many blocks a self-powered design needs. Decide
  whether 3.3-3.7 can reach it or whether the Java-style constructor is needed.
- [-] 3.9 **Specific-order driver**: `drive.py` mode with a fixed chosen order, so a design for
  one order can be tested before worrying about every order.
- [-] 3.10 **Angry-moving exception** (0.6): if it gives power-free actions for some chunk
  phase, try to use it for the holds.
- [p] 3.11 **Java-style constructor port** (last resort): sketch the register machine + arm
  with the gadgets in `README.md`, estimate block count and period.
- [ ] 3.12 **Verification of any candidate**: 20 seeds x phases, then exhaustive orders over
  one period if the per-tick piston count is small, then Lean (2.8, 2.9).

- [x] 2.10 Kind preservation over a run (no rod/redstone/solid stays so; observer count fixed), to turn the hypotheses of `speed_bound_pow` into hypotheses on the start state.
  Done: `KindPreserve.lean` (`stateAt_kindsOK`, `stateAt_no_rod_redstone`, `stateAt_no_hard`,
  `speed_bound_pow_NK`). Follow-ups done: `PulseTwo.lean` (`stateAt_pulses_two`: an observer
  never pulses at two consecutive stages) and `SpeedObs.lean` (`pl1_obs_bound2`: observer-powered
  PL1 machines <= 1.5 bps; PL2 <= 2.7, PL3 <= 3.65).
- [p] 2.11 Speed bound with solid fan-out (<= 5 pistons per pulse through a solid) and with
  redstone blocks (a powered piston cannot retract, so every cycle near a source needs the source
  to move away or be moving). Paper first.

- [x] 2.12 Lean version of THEORY 1.14 (**done: `pl1_obs_one`, `SpeedObsPL1.lean`**) (observer-powered PL1 <= 1 bps): X-sum ledger split by
  kind (pistons / observers / others, forward minus backward moves), one forward move per cycle,
  pulses <= observer moves, cycles >= 2N - O per cell.
  Pieces in Lean: extensions(t+1) <= pulses(t) + tokens (`restPw`, `run_ext_le_pulses`);
  pulses(t+2) on observers moved in tick t (`tick_pulses_obs`, `PulseTwo.lean`); pairs <= N-K
  (`stateAt_pulses_two`); extension rate <= K/4 (`stateAt_ext_rate`, `ExtRate.lean`); the hiD
  chain per direction (`TickResult2.hiD d`); signed X ledger by kind (`XLedger.lean`, in
  progress). Missing: the per-list cost bound (THEORY 1.14 "Lean route": a list owned by a
  piston with `moveDx = 1` costs <= 2, `0` costs <= 1 (observer), `-1` costs <= 0, at PL1),
  the sum over directions, and the final assembly like `speed_bound_pow2`.
- [x] 2.13 (**done: `pl1_one_obs`, `PL1/OneObserver.lean`**, bound K+2) **Lean THEORY 1.15, token-free form** (`PL1/OneObserver.lean`): one observer,
  `ObsPowered`, PL1, every extension powered in its own tick => min X of non-observers rises by
  at most K+2 (no flight). Pieces so far: per-tick invariant, `tick_no_obs_push`,
  `card_pulses_le_one`; one compile error at line 406. Missing: counting (extensions <= 1 +
  observer pulls), rear lemma (rear non-observer moves only by pulls), assembly.
- [x] 2.14 (**done: `pl1_one_obs_no_flight`, `PL1/TokenOracle.lean`**) **Lean: the oracle that runs the powered piston last** (THEORY 1.15 loophole):
  build the oracle run tick by tick, prove "every angry piston is powered" along it, conclude
  the token-free hypothesis of 2.13. Result: no single-observer PL1 machine flies under every
  order.
- [x] 2.15 (**done: `pl1_one_source`, `PL1/OneSource.lean`**, any number of pistons, calm tick starts) **Lean THEORY 1.16** (one redstone block or rod, one -X piston, token-free): the
  source is never pushed, the window argument for Q, everything stays near the source.
- [p] 1.17 (notes in THEORY 1.15 end; 1.17a: tokens need a dangerous piston whose chunk runs after its finisher's, which under a fixed chunk order needs a -X/-Z push of an angry piston across a border; 1.17b: one observer + solids, powered ticks are isolated; open: an order that works every tick; now the step that matters, since one-chunk forms are not a real case for flyers) **1.16 across chunk borders** (paper): several powered pistons per tick; find an
  oracle (or another argument) that keeps the run token-free, or bound token firings.
- [p] 1.18 (THEORY 1.18 table; 1.19 one permanent source out with any pistons; 1.20 one emitter plus solids out (token-free); 1.21 sources must push each other; open: two sources, multi-chunk) **Minimum power supply** (paper): what power does a PL1 flyer need? One observer is
  out (1.15), one redstone/rod with one -X piston is out (1.16). Two observers that fire each
  other (clock) work as power. Aim: "a flyer needs a cross-firing observer pair, or a permanent
  source plus two -X pistons, or ...".
- [x] 2.16 (**done: `PL1/AngryPw.lean`**, commit cac89e4: `tokenFree_of_oneChunk` with no anger hypothesis, `pl1_one_source_1ch`, `pl1_one_obs_adv_1ch`; the clean AngryPw invariant is false for moving angry pistons, `not_angryPw_of_moving`) **Lean: weaken calm tick starts** to "every angry piston at a tick start is powered"
  (true in one chunk; calm starts fail when a blocked piston stays powered by a permanent source),
  and prove it for one-chunk runs. (Subagent running.)
- [x] 2.17 (**done: `pl1_one_emitter`, `PL1/OneEmitter.lean`**, commit 8f62a19; no glue hypothesis needed) **Lean THEORY 1.20**: one emitter (observer, rod or redstone) plus any solids, no glue,
  never flies (`PL1/OneEmitter.lean`). (Subagent running.)
- [x] 1.20 (paper THEORY 1.20, Lean `pl1_one_emitter`) **One power-emitting block plus solids** never flies in
  token-free runs: the source is never pushed, and each pull lands it at most 1 behind its
  puller's power, so its X never exceeds the start max.
- [p] 1.21 (paper + Lean `pl1_leapfrog`; 1.22: pushes never let an emitter overtake) **Two
  sources**: what geometry lets two sources leapfrog with P, Q, U, D? 6-block case open.
- [x] 2.18 (**done: `PL1/OneEmitterChunk.lean`**, 829ffec: `pl1_one_emitter'` under AngryPw, `_1ch` forms; key step `turn_ebnd_of_fire` needs only token-free firing) **Lean: `pl1_one_emitter` in one chunk**.
- [x] 2.20 (**done: `PL1/Overtake.lean`**, dcaf392: `push_src_behind`, `follower_not_pushed`, `tick_leapfrog_leader`) **Lean 1.22**.
- [x] 2.21 (**done: `tick_tokenFree_ordered`, `tokenFree_of_ordered`, `PL1/TokenOrder.lean`**, 75a74ff) **Lean 1.17a core**: a tick whose chunk order puts every dangerous piston no later than its finisher is token-free (`PL1/TokenOrder.lean`, subagent running). With 2.18 this reduces "one emitter never flies under every order" to the existence of such an order every tick.
- [x] 2.19 (**done: `pl1_leapfrog`, `tick_leapfrog`, `PL1/LeapFrog.lean`**, commit e2e41ca) **Lean THEORY 1.21 leapfrog**.
- [ ] 2.22 **Lean 1.17a order consistency** (`PL1/TokenOrder2.lean`, subagent running): an ordered tick leaves every dangerous piston no later than its new finisher, up to a border crossing.
- [ ] 2.23 **Lean: `pl1_one_emitter` from `TokenFree`** (`PL1/OneEmitterTF.lean`, subagent running).
- [x] 2.8 (partial) `Diamond.lean`: `foldlM_perm_of_diamond`, `chunkTurn_eq_of_diamond`,
  `tick_eq_of_turnsOK`. One-step check: `DiamondInv.lean` (`diamondOK_of_inv`,
  `turnsOK_of_inv`, `tick_eq_of_inv`): an invariant kept by piston turns plus pairwise
  commutation on it gives order independence, no path recursion. Still open: a footprint
  (frame) lemma saying turns with disjoint cells commute, which would make the check local.

## 4. Housekeeping (after each item, not at the end)

- [x] 4.1 (kept up after each item this session) Results into `movegame/README.md`, `skeleton/README.md` or a new README, and
  `HANDOFF.md`.
- [x] 4.2 (kept up after each item this session) New Lean theorems into `formal/README.md` and `formal/Formal.lean`; build clean, no
  `sorry`, axioms checked.
- [x] 4.3 (kept up after each item this session) New tools into `tools/` and the root `README.md`.
- [x] 4.4 (kept up after each item this session) `flyers/RESEARCH_LOG.md` and `flyers/WIP/experiments/INDEX.md`.

## Log

One line per finished item: date, time, item, evidence.

- 2026-12-02 01:50 checklist written.
- 2026-12-02 02:26 0.1-0.6 done (THEORY.md section 0, read from src/sim.rs). 1.1-1.9, 1.13 on paper (THEORY.md section 1): counting cannot forbid PL1 (shuttles 1->2 pulses); adversarial order undoes any unheld sticky drop, so every-order drops need holds.
- 2026-12-02 02:31 2.5 done: `PL1/MoveGame.lean` (`witness_valid`, `witness_drops`, `moveGame_flies`, by decide + translation lemma). 2.2 done: `TickResult2.restPw`, `PowerTick.lean` (`tick_ext_le_powered`, `tick_ext_le_pulses`, `run_ext_le_powered`, `run_ext_le_pulses`); full build clean, standard axioms.
- 2026-12-02 02:36 2.1 + 2.3 done: `tick_pulses_sub` (pulses after a tick lie on cells moving at its start), `run_ext_le_moves` (observer-only: extensions in ticks 2..n+1 <= blocks moving at starts of ticks 0..n-1 + const). `PowerTick.lean`, standard axioms.
- 2026-12-02 02:39 3.1 ledger (demand 17 pulses at 13 (stage, cell) pairs, supply 1); 3.6/3.7 dropped (k copies supply k, demand 17k); 3.5 redstone in place of O deadlocks Q; 3.8 estimate >= ~13 blocks (5 + 2 clocks), realistically 20-30; 3.9/3.10 dropped with reasons; 3.11 sketched. All in CONSTRUCTION.md.
- 2026-12-02 02:42 1.12 done in Lean: `speed_bound_pow` (`SpeedPower.lean`): observer-only machines with <= W pending pulses per stage have speed <= 10*PL*W/N bps (PL1, one observer: 10/N). Hypotheses are on all reachable states; added 2.10 to discharge them.
- 2026-12-02 02:54 2.10 done (`KindPreserve.lean`), 2.9 answered (Verify.lean = permutation check). New: `PulseTwo.lean` + `SpeedObs.lean`: observer-powered machines <= 5*PL*(N-K)/N bps; with the forward bound PL1 <= 1.5 bps (< 5/3), PL2 <= 2.7, PL3 <= 3.65. Bank check: no observer-powered flyer in flyers/bank (all 118 use slime/stone/etc. or sources), no bound violated. Full build clean (6487 jobs), commit ba7ebc1.
- 2026-12-02 03:06 2.8 partial (`Diamond.lean`), 2.11 fan-out part done (`SpeedFan.lean`: no rods/redstone at PL1 <= 1.9 bps). Paper: THEORY 1.10 (strict 5-block game never advances), 1.14 (observer-powered PL1 <= 1 bps, with a per-move cost ledger as the Lean route; item 2.12). Commits 05a34e0, cad54c5, 7e74c57. Running: MoveStrict.lean (2.6), XLedger.lean (2.12 step 1).
- 2026-12-02 03:08 2.6 done: `strict_no_advance` (`PL1/MoveStrict.lean`, any box, standard axioms, full build 6493 jobs). `ExtRate.lean` (`stateAt_ext_rate`: <= K*T/4 + K extensions), commit 9d30f88.
- 2026-12-02 03:18 2.12 done: `pl1_obs_one` (observer-powered PL1 machines <= 1 bps) with `XLedger.lean` (exact signed X ledger by kind), `DirChain.lean`, `ExtRate.lean`, `ObsCost.lean` (`tick_cost`, `pulses_le_obsMoves`), `Obs1Count.lean`, `SpeedObs1.lean`. Full build 6507 jobs, standard axioms, commit 5ed96da.
- 2026-12-02 03:28 1.10: plain sideways variants in Lean (`strict_no_advance2`). Speed: observer-powered PL2 <= 2.61, PL3 <= 3.6 (`SpeedObsPL2.lean`, `tick_cost_pl`).
- 2026-12-02 03:35 2.8: `DiamondInv.lean` (one-step commutation check). THEORY 1.14: PL2/PL3 observer bounds, period budget for 1.11 (5-block observer case needs >= 9 extensions and 9 observer moves per period, period >= 18 ticks).
- 2026-12-02 03:36 1.11 observer case: THEORY 1.15, one observer is not enough at PL1 (token-free runs, e.g. one chunk): an observer in front of a piston cannot power it, so the single observer is never pushed, only pulled; each pull buys one extension, so pulls of non-observers are bounded by K+1 and the rear non-observer never advances. Remaining for 1.11: redstone block and rod as the single source, and the multi-chunk token loophole.
- 2026-12-02 03:40 1.11 on paper for token-free runs: THEORY 1.16, a single redstone block or rod is never pushed, moves +X only by Q's pulls, and each such pull needs two -X pulls by P inside Q's extension window, so it never gets more than 2 cells ahead and every block stays near it. With 1.15: no 5-block PL1 flyer in one chunk.
- 2026-12-02 03:41 THEORY 1.15 loophole closed for one observer: the oracle that runs the powered piston last keeps every run token-free (invariant: angry pistons are powered; uses no consecutive pulses), so a single-observer PL1 machine never flies under every order.
- 2026-12-02 03:44 3.3: design rules from 1.15/1.16 in CONSTRUCTION.md (a piston never pushes its own power source; no self-firing shuttle; skeleton + unit firing constraints). THEORY 1.16 generalized: one redstone/rod with one -X piston never flies (one chunk).
- 2026-12-02 09:35 2.13, 2.14 done: THEORY 1.15 fully in Lean. `pl1_one_obs_no_flight`: a Wf observer-powered PL1 state with at most one observer and no stray anger has an oracle along which it advances at most a constant (no flight under every order). Running: 2.15 (1.16 in Lean, subagent).
- 2026-12-02 09:40 1.18: THEORY 1.18 table of excluded power supplies; 1.16 extended to at most two -X pistons (each backward move of R lies in at most one window per -X piston); single observer + solids: observer still never pushed, counting open.
- 2026-12-02 09:45 2.15 done (`pl1_one_source`, commit d45e9eb; invariant replaces the window count, any number of -X pistons). THEORY 1.19 (one permanent source out), 1.20 (one emitter + solids out, token-free, paper), 1.21 (sources must leapfrog). 2.16, 2.17 running.
- 2026-12-02 09:48 2.17 done (`pl1_one_emitter`, 8f62a19: one observer/rod/redstone, any pistons and solids, calm starts, every block X <= B+4). THEORY 1.17a: under a fixed chunk order tokens need a chunk-border crossing. 1.20 needs no glue hypothesis (PL1 moves one block).
- 2026-12-02 09:52 2.16 done (`PL1/AngryPw.lean`, cac89e4): one-chunk runs are token-free with no anger hypothesis; one rod/redstone and one observer never fly in one chunk (Lean). THEORY 1.17b (oracle notes, one observer + solids), 1.22 (pushes never let an emitter overtake).
