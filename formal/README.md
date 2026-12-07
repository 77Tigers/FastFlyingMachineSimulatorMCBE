# Formal semantics of the FastFlyer simulator (Lean 4)

A Lean 4 + Mathlib formalisation of the tick rules in [`src/sim.rs`](../src/sim.rs),
and machine-checked theorems about **every** run: every update order, not samples.

Toolchain: `leanprover/lean4:v4.36.0` (pinned in `lean-toolchain`, the version Mathlib uses).
Build: `cd formal && lake exe cache get && lake build` (the first build downloads Mathlib).

## Results at a glance

All for every update order (oracle), from well-formed states, no `sorry`; only the PL3 flyer
check also trusts `native_decide`. `K` = pistons, `N` = blocks other than arms.

| theorem | file | statement |
| --- | --- | --- |
| `speed_bound` | `SpeedBound.lean` | speed ≤ 20·PL/(2·PL+3) bps |
| `speed_bound_rest` | `SpeedRest.lean` | speed ≤ 10·PL·K/(PL·K+2N) bps |
| `speed_bound_fwd` | `SpeedFwd.lean` | speed ≤ 10·PL·K/(PL·K+4N) bps; so ≤ 10·PL/(PL+4): PL1 2, PL2 3.33, PL3 4.29, PL4 5, PL5 5.56, PL12 7.5 |
| `speed_bound_pow` | `SpeedPower.lean` | power bound: if every reached state is powered only by observers (no rod, redstone block or hard-powered block) and has at most `W` pending pulses (e.g. `W` observers), speed ≤ 10·PL·W/N bps (one extension per pulse, one forward move per cycle). PL1 with one observer: 10/N, below 2 bps from N = 6. Start-state versions: `speed_bound_pow_start`, `speed_bound_pow_NK` (`KindPreserve.lean`) |
| `KindsOK`, `stateAt_kindsOK`, `stateAt_no_rod_redstone`, `stateAt_no_hard`, `speed_bound_pow_NK` | `KindPreserve.lean` | a tick never creates a block kind that was not there (moves keep kinds; a turn only adds pistons and arms); so a start state without rods/redstone keeps none, one without solid blocks has no hard power ever; the power bound with W = N − K and hypotheses on the start state only |
| `card_powered_le_fan`, `speed_bound_pow2_pw`, `speed_bound_fan_start`, `pl1_norod_bound` | `SpeedFan.lean` | with solid blocks allowed (hard power) but no rods or redstone blocks, one pulse powers at most 6 pistons (the faced cell, or the 5 other neighbours of a faced solid); so speed ≤ 30·PL·(N−K)/N, and **PL1 machines without rods and redstone blocks stay ≤ 1.9 bps** (below the general 2) |
| `counting_ext`, `stateAt_ext_rate` | `ExtRate.lean` | extension rate: over T ticks at most K·T/4 + K extensions start (each occupies a piston in rest, state 1, 2, 3); a piece of the observer-only PL1 ≤ 1 bps plan (THEORY 1.14 in `pl1_constructor_20261202`) |
| `strict_no_advance` | `PL1/MoveStrict.lean` | the strict PL1 move game (no drops: `P` only pushes, sticky `Q`/`U`/`D` only pull) with blocks `P Q U D O` never returns to its shape shifted by +1 in X, in any box: `U`, `D` keep their lanes, `U`'s lane keeps its members, `P`, `Q`, `U` share it with a fixed order, and `U` cannot be between `P` and `Q`. With `moveGame_flies` (relaxed game flies): drops are necessary for five blocks |
| `strict_no_advance2` (with `strict_no_advance_of_2`) | `PL1/MoveStrict2.lean` | the same for every sticky/plain choice of the sideways pistons `U`, `D` (`stU stD : Bool`): `U` is Y-moved only by `D`, always the way `stD` sets, so lanes keep their members; one proof via `chain_const'`. Recovers `strict_no_advance` at `stU = stD = true` |
| **`pl1_one_obs`**, `pl1_one_obs_adv(_calm)`, `pl1_one_obs_speed(_calm)` (with `tick_no_obs_push`, `card_powered_le_one`, `tick_tokenFree`, `tick_low`, `counting_one`, `TurnCase`/`turn_cases`, `tick_inv`) | `PL1/OneObserver.lean` | **one observer is not enough at PL1** (THEORY 1.15): with `ObsPowered` and at most one observer, along a token-free run (every extension powered in its own tick; follows from calm tick starts, `NoAngry (tickStart _)`), the least X of the non-observers rises by at most K+2. Key step: a piston is never powered from its front cell, so the observer is never pushed, only pulled, and each pull pays for one extension |
| **`pl1_one_obs_no_flight`** (with `lastOracle`, `tokOracle`, `lastOracle_tick`, `tick_inv_any`, `turn_angry`, `AngryOK`, `oneObs_calm`, `pw_not_twice`) | `PL1/TokenOracle.lean` | **no single-observer PL1 machine flies under every order**: the oracle that runs the (single) powered piston last, its chunk last, keeps every tick start calm (an angry piston is nonmoving and unpowered next stage: one observer never powers at consecutive stages), so `pl1_one_obs` applies along it |
| **`pl1_one_source`**, `pl1_one_source_adv` (with `Bnd`, `turn_bnd`, `tick_bnd`, `powered_side_rr`, `pulled_mem`, `disc_mem_first`, `OneRR`) | `PL1/OneSource.lean` | **one rod or redstone block is not enough at PL1** (THEORY 1.16, any number of pistons): with no observer and no solid, at most one rod/redstone block `R`, and calm tick starts, every block stays at X <= B + 3 forever (B = start max X). Invariant: `R` is never pushed; a frozen `-X` piston was powered by `R` from a non-front side at its extension, so it sits at X <= B + 1 and pulls `R` to X <= B |
| **`pl1_one_emitter`**, `pl1_one_emitter_adv` (with `EBnd`, `powered_src`, `src_x`, `Pos.add2_ne_add`, `turn_ebnd`, `tick_ebnd`) | `PL1/OneEmitter.lean` | **one power-emitting block is not enough at PL1, whatever else the machine holds** (THEORY 1.20): at most one observer, rod or redstone block, any pistons and any solids (stone, glazed, slime, honey: fan-out through hard power included), calm tick starts: every block stays at X <= B + 4. A powered piston is within reach of the emitter (directly or through one solid), the emitter is never pushed, and a pull lands it at most at its puller's power X |
| **`pl1_one_emitter'`**, `pl1_one_emitter_adv'`, `pl1_one_emitter_1ch`, `pl1_one_emitter_adv_1ch` (with `turn_ebnd_of_fire`, `tick_ebnd'`, `tick_ebnd_oneChunk`, `stateAt_em_card`, `adv_of_ebnd`) | `PL1/OneEmitterChunk.lean` | `pl1_one_emitter` under the weaker run hypothesis `AngryPw` (every angry piston at a tick start is powered) and in the one-chunk form with no anger hypothesis. The key step `turn_ebnd_of_fire` needs only: a piston that fires this turn is powered at the tick's power stage (token-free) |
| **`tick_tokenFree_ordered`**, `tokenFree_of_ordered`, `orderedTick_of_oneChunk` (with `OrderedTick`, `tickOrder`, `NoMovA`, `KeepInv`, `tick_inv_ordered`, `inv_chunksO`) | `PL1/TokenOrder.lean` | **tokens need a finisher-first chunk order** (THEORY 1.17a): if in a tick's chunk order every angry moving piston's chunk comes no later than the chunk of the piston that finishes its move, the tick is token-free (every piston in state 1 after it was powered at its power stage). Generalises the one-chunk result; reduces every-order non-flight of token-free arguments to choosing such an order every tick |
| **`pl1_one_emitter_tf`**, `pl1_one_emitter_adv_tf` (with `turn_ebnd_tf`, `tick_ebnd_tf`) | `PL1/OneEmitterTF.lean` | THEORY 1.20 with `TokenFree` as the only run hypothesis: one observer, rod or redstone block, any pistons and solids, every extension powered in its own tick => every block stays at X <= B + 4. The AngryPw, one-chunk and calm versions follow (examples in the file); with `tokenFree_of_ordered` it holds for every finisher-first ordered oracle |
| **`pl1_leapfrog`**, `tick_leapfrog`, `pl1_leapfrog_one` (with `LBnd`, `Leap`, `leap_other`, `turn_lbnd`, `tick_lbnd`) | `PL1/LeapFrog.lean` | **the leapfrog rule** (THEORY 1.21), any number of emitters (observer/rod/redstone), any solids, PL1, calm tick starts: emitters stay at X <= B (and frozen `-X` pistons at <= B+1) unless some tick has a powered `+X` piston with an emitter in front that would land above B; then that piston is powered by a *different* emitter `r` at X <= B (`tick_leapfrog`). So the front emitter only gains ground by a push that another emitter fires |
| **`push_src_behind`**, `follower_le_pushed`, `follower_not_pushed`, `tick_leapfrog_leader` (with `powered_src_solid`) | `PL1/Overtake.lean` | **a push never lets an emitter overtake** (THEORY 1.22): a powered `+X` piston has a powering emitter at X <= the pushed cell's X, strictly below when no solid sits beside the piston. With two emitters and no solids, the pushed emitter is strictly ahead of the other, and a tick that breaks the leapfrog bound pushes the strict leader |
| **`pl1_one_source_1ch`**, `pl1_one_source_adv_1ch`, `pl1_one_obs_adv_1ch`, `tokenFree_of_oneChunk`, `tick_tokenFree_oneChunk`, `pl1_one_source'`, `tokenFree_of_angryPw`, `not_angryPw_of_moving` (with `AngryPw`, `CalmInvP`, `CalmInvM`, `tick_inv_oneChunk`, `OneChunk`) | `PL1/AngryPw.lean` | **one chunk is token-free, with no anger hypothesis**: if all pistons stay in one chunk at every tick start, every extension is powered in its own tick (`tokenFree_of_oneChunk`), so one rod/redstone (`pl1_one_source_1ch`) and one observer (`pl1_one_obs_adv_1ch`) never fly there (a weak statement for flyers, which leave every 16-wide chunk; the useful part is the token-free machinery). Also: the weaker run hypothesis "every angry piston at a tick start is powered" (`AngryPw`) suffices for `pl1_one_source'`, but it can fail even in one chunk (`not_angryPw_of_moving`: a failed piston pushed later in the tick is angry and moving) |
| `turn_xsum`, `tick_xsum`, `St.moveDx` | `XLedger.lean` | exact signed X ledger for any block class `P` (not arms): after a tick, `xsum P` = before + Σ over list owners of `moveDx · lcount P` (`moveDx` = +1/−1/0 for the X direction the owner's list moved). Lower and upper bounds at once; used for kind-weighted potentials |
| `nState_eq_sum_nSD`, `chain_sum`, `stateAt_retract_le` | `DirChain.lean` | pistons in a state split by facing; per facing, retractions over a run ≤ extensions + constant |
| `DiamondOK`, `foldlM_perm_of_diamond`, `chunkTurn_eq_of_diamond`, `tick_eq_of_turnsOK` | `Diamond.lean` | the diamond lemma: if every two remaining piston turns commute from every state reached along the way, every piston order of a chunk turn gives the same result; `TurnsOK` along the chunk order makes a tick independent of the piston orders. Meant to replace the k! piston permutations of `Verify.lean` by pairwise checks (the check itself is not yet efficient: `DiamondOK` recurses over all subsets' orders) |
| `diamondOK_of_inv`, `turnsOK_of_inv`, **`tick_eq_of_inv`** | `DiamondInv.lean` | the one-step version: if piston turns keep an invariant `I` and any two different turns commute from every context satisfying `I`, `DiamondOK`/`TurnsOK` hold and the tick does not depend on the piston orders (no recursion over paths) |
| `tick_pulses_two`, `stateAt_pulses_two` | `PulseTwo.lean` | an observer never pulses at two consecutive power stages: pulses after a tick sit on observers that were moving at its start, pulses before it on observers that were not, so two consecutive states have at most N − K pulses together |
| **`pl1_obs_one`** (with `tick_cost`, `pulses_le_obsMoves`, `cost_sum`, `counting_obs1`, `speed_bound_obs1_of`, `psiW_ge`) | `SpeedObsPL1.lean`, `SpeedObs1.lean`, `ObsCost.lean`, `Obs1Count.lean` | **an observer-powered machine at push limit 1 (`ObsPowered`: no rod, redstone or solid block) never beats 1 block per second.** Weigh the X sum 2 for non-observers, 1 for observers (`psiW`); at PL1 a tick raises it plus the observers it moves by at most 2 per new `+X` extension / `-X` retraction and 1 per sideways one (`tick_cost`), i.e. ≤ 2 per extension over a run; each extension needs a pulse and each pulse an observer move (`pulses_le_obsMoves`), so `psiW` rises ≤ 1 per extension; extensions ≤ K/4 per tick (`ExtRate`) and ≤ (N−K)/2 (`PulseTwo`); `psiW ≥ (N+K)·minX`. Speed ≤ 10·min(K/4,(N−K)/2)/(N+K) ≤ 1 |
| `tick_cost_pl` (with `lcount_add_le_pl`, `key_bound_pl`) | `ObsCostPL.lean` | `tick_cost` at any push limit: a tick raises `psiW` plus the observers it moves by at most `PL ·` (2 per new `+X` extension / `-X` retraction, 1 per sideways one) |
| `speed_bound_obsW_of`, `counting_obsm`, **`speed_bound_obsW`** | `SpeedObsPL.lean`, `SpeedObsPL2.lean` | observer-powered machines (`ObsPowered`) at any push limit: speed ≤ `5·(2PL−1)·(N−K)/(N+K)` (each extension costs ≤ 2PL of `psiW`, pays 1 back with an observer move; ≤ (N−K)/2 extensions per tick) |
| **`pl2_obs_bound3`**, **`pl3_obs_bound3`** (with `obsW_split`, `obsW_bound_split`) | `SpeedObsPL2.lean` | **observer-powered PL2 ≤ 2.61 bps, PL3 ≤ 3.6 bps** (weighted bound against the forward bound, split at piston share 141/200 and 3/4; exact crossings ≈ 2.604 and ≈ 3.596). Improves `pl2_obs_bound2` (2.7) and `pl3_obs_bound2` (3.65) |
| `ObsPowered`, `speed_bound_obs`, `speed_bound_pow2`, `speed_bound_obs2`, `pl1_obs_bound2`, `pl2_obs_bound2`, `pl3_obs_bound2` (and the one-state `pl1/2/3_obs_bound`) | `SpeedObs.lean` | machines powered only by observers (`ObsPowered`: no rod, redstone block or solid block at the start): speed ≤ 5·PL·(N−K)/N; combined with the forward bound 10·PL·K/(PL·K+4N) at the crossing of the piston share: **PL1 ≤ 1.5 bps** (exact 5(7−√41)/2 ≈ 1.492, so below 5/3), PL2 ≤ 2.7 (10(2−√3) ≈ 2.68), PL3 ≤ 3.65 (≈ 3.625); `obs_bound_split` gives any PL from a split point |
| `pl12_five_bps_of_ratio3` | `SpeedFwd.lean` | PL12 and N ≥ 3K ⇒ ≤ 5 bps (all PL12 bank flyers) |
| `compactSlime_flies` | `Flyers/PL3.lean` | a PL3 flyer exists (≥ 1 block per 6 ticks forever) |
| `noPow_bounded` | `NoPower.lean` | no power source in the run ⇒ at most 2K moves |
| `pl1_xonly_speed0` | `PL1/NoFlyer.lean` | PL1, all pistons face ±X ⇒ speed 0 |
| `pl1_flyer_needs` | `PL1/Needs.lean` | a PL1 flyer needs a +X piston, a sticky −X piston, a sideways piston and a power source |
| `pl1_needs_two_side_rows` | `PL1/SideRow.lean` | a PL1 flyer needs sideways pistons in at least two different rows |
| `pl1_needs_side_reach` | `PL1/SideReach.lean` | a PL1 flyer needs a sideways piston with another sideways piston in the row it pushes into or pulls from |
| `pl1_needs_opposite` | `PL1/SideClosure.lean` | a PL1 flyer needs two sideways pistons facing opposite directions (+Y and −Y, or +Z and −Z) |
| `pl1_planes` | `PL1/SidePlanes.lean` | with no ±Z sideways pistons, a PL1 flyer needs a Z plane holding both a +Y and a −Y piston |
| `pl1_outside_closure` | `PL1/SideClosure.lean` | rows outside any set of rows closed under the sideways pistons' push/pull steps never change; an O block there is stuck |
| `pl1_unreached_row` | `PL1/SideReach.lean` | if no sideways piston can move another, every non-(+X or sticky −X piston) block, e.g. each power source, must lie in a row some sideways piston pushes into or pulls from |
| `turn_step1`, `stateAt_steps1` | `PL1/Move.lean` | the PL1 move law, any facings: a piston turn moves at most one block one cell, pushed by the extending piston just behind it or pulled by the retracting sticky piston two cells ahead; every run is a chain of such steps |
| `pl1_five_blocks` | `PL1/Five.lean` | a PL1 flyer has at least 5 blocks (+X piston, sticky −X piston, power source, two opposite sideways pistons); 5 is tight for movement (move game) |
| `card_powered_le_pulses`, `turn_new_pulse`, `turn_new_pulses_card`, `tickStart_no_pulse`, `turn_potential_card`, `tick_pulses_le` | `PowerCount.lean` | with no rod, redstone block or hard-powered block, the pistons powered at a stage are at most the pending observer pulses (one piston per pulse); a piston turn creates a pulse only on a block whose move it finishes, so at most as many new pulses as its list is long; the power stage consumes every pulse; one turn raises (pending pulses ∪ unfinished moves) by at most the blocks it moves; so the pulses after a tick are at most the unfinished moves at its start plus PL per piston turn (any push limit) |
| `TickResult2.restPw`, `tick_ext_le_powered`, `tick_ext_le_pulses`, `run_ext_le_powered`, `run_ext_le_pulses`, `tick_pulses_sub`, `run_ext_le_moves` | `Lemmas/RestTick.lean`, `PowerTick.lean` | extensions need power: the pistons that start an extension in a tick (state 1 afterwards) plus the angry tokens left are at most the pistons that tick's power stage powers plus the angry tokens before; summed over a run, extensions in the first `n` ticks ≤ powered pistons at those ticks + the angry tokens at the start; with no rod, redstone block or hard-powered block, ≤ observer pulses + angry tokens (one extension per pulse; any push limit). Every pulse after a tick sits on a block that was moving at its start, so with observer-only power the extensions in ticks 2..n+1 are at most the blocks moving at the starts of ticks 0..n-1, plus a constant: every extension is paid for by a move two ticks earlier |
| `witness_valid`, `witness_drops`, `step_shift`, `moveGame_flies` | `PL1/MoveGame.lean` | the PL1 move game (the move law of `PL1/Move.lean` with power, timing and arms relaxed): five blocks (`+X` piston, sticky `-X`, sticky `+Y`, sticky `-Y`, a power block) return to their shape shifted +1 in X after 13 moves, 4 of them drops; repeated n times they advance n. With `pl1_five_blocks`, five is exactly the movement minimum |
| `pl2_flyer_needs` | `PL2/Needs.lean` | a PL ≤ 2 flyer needs a +X piston, a sticky −X piston and a power source |
| `noGlue_flyer_needs` | `PL2/Needs.lean` | the same at any push limit for machines without slime or honey |
| `rows_need_Q`, `rows_need_P` | `PL2/Rows.lean` | any PL, ±X pistons only, no glue: every row's second block is a sticky −X piston, and a +X piston is among the PL blocks behind its front block |

Open: whether a PL1 or PL2 flyer exists (PL1: movement alone cannot rule it out, see the move law section); ≤ 5 bps at PL12 for machines with fewer than 3 blocks
per piston.

## First bound (`Formal/SpeedBound.lean`)

`FF.speed_bound` ([Formal/SpeedBound.lean](Formal/SpeedBound.lean)): from any well-formed
state, under every oracle, the minimum X of the flyer after `t` ticks is at most

    min X at the start + (2·PL / (2·PL + 3)) · t + C

for a constant `C` that depends only on the start state. `PL` is the push limit and one tick is
0.1 s, so the speed is at most **20·PL / (2·PL + 3) blocks per second**:

| push limit | 3 | 5 | 8 | 12 | 13 | any |
| --- | --- | --- | --- | --- | --- | --- |
| speed bound (bps) | 6.67 | 7.69 | 8.42 | 8.89 | 8.97 | < 10 |

Corollaries in the same file:
* `no_flyer_10bps`: no flyer reaches 10 bps, at any push limit;
* `no_flyer_9bps`: at push limit 13 or less no flyer beats 9 bps;
* `buildable_no_9bps_pl5` (the warm-up): from a buildable state at push limit 5, no run
  beats 9 bps.

The bound is uniform (one constant for all runs), so it rules out "some run is faster" in any
reasonable reading. `Formal/Speed.lean` holds the two statement forms (`AlwaysAtMost`, and
`CanBeFasterThan`, which is one reading of "faster", not a settled definition).

### Second bound: pistons must rest (`Formal/SpeedRest.lean`)

`FF.speed_bound_rest`: from a well-formed state with `K` pistons and `N > 0` blocks (arms not
counted), every run under every oracle has speed at most

    10 · PL · K / (PL · K + 2 · N)   blocks per second   (up to a constant).

Corollaries: `speed_bound_rest_uniform` (at most `10·PL/(PL+2)`, so 8.57 at push limit 12,
better than the first bound's 8.89), `pl12_bound` (60/7 bps at PL12) and
`pl12_five_bps_of_ratio` (at PL12, a flyer with at least 6 blocks per piston never beats
5 bps). For the four PL12 bank flyers the bound is 5.22, 5.71, 6.26 and 6.52 bps; over the
whole bank it is always at least 1.67 bps above the measured speed.

Why: a piston cannot be moved during the at least three tick ends of each push-pull cycle
(states 1, 2, 3), nor in the tick before it extends (a piston moved in a tick is not
powered in the next one; an `angry` one must have failed while resting earlier, which the
potential in `Lemmas/Rest.lean` accounts for). Every piston must itself keep up with the
flyer, so it completes at most `(1 - v)/4` cycles per tick, each moving at most `2·PL`
blocks, while all `N` blocks move `v` per tick.

* `Lemmas/Cls.lean`: per action, the pistons' X sum rises by at most the number of pistons moved.
* `Lemmas/Rest.lean`, `Lemmas/RestTick.lean`: per tick, new extensions + angry tokens after
  ≤ resting pistons + angry tokens before; pistons in states 1, 2 before = in states 2, 3 after
  (as counts); the pistons' X sum rises by at most the number of moving pistons.
* `Counting2.lean`: the run-level arithmetic.

### Third bound: only one move per cycle carries blocks forward (`Formal/SpeedFwd.lean`)

`FF.speed_bound_fwd`: from a well-formed state with `K` pistons and `N > 0` blocks, every run
under every oracle has speed at most

    10 · PL · K / (PL · K + 4 · N)   blocks per second   (up to a constant).

Why: a `+X` piston pushes forward but pulls backward, a `-X` piston pushes backward but pulls
forward, a sideways piston moves nothing along X. So of the two moves of a push-pull cycle at
most one raises the X sum, by at most `PL`: the factor `2·PL` of the rest bound becomes `PL`.

Since `K ≤ N` this gives, for every machine (`pl1_bound` ... `pl5_bound`, `pl12_bound_fwd`):

| push limit | 1 | 2 | 3 | 4 | 5 | 12 |
| --- | --- | --- | --- | --- | --- | --- |
| speed bound (bps) | 2 | 3.33 | 4.29 | 5 | 5.56 | 7.5 |

`pl12_five_bps_of_ratio3`: at PL12 a machine with at least 3 blocks per piston never beats
5 bps. All four PL12 bank flyers have more than 3 (their bounds are 3.5 to 4.8 bps), and over
the whole bank the bound is never below the measured speed (closest: the PL3 flyers, 2 vs 1.67).

* `Lemmas/Count.lean` (`Dir.fw`, `count_ext_fw`, `count_retract_fw`): a move along `d` raises
  the X sum by at most `|S|·fw d`, with `fw +X = 1` and `fw d = 0` otherwise.
* `Lemmas/Turn.lean` (`fwdLen`, `TurnEffect.phiF`, `dirK`), `Lemmas/Tick.lean`,
  `Lemmas/RestTick.lean` (`TickResult2.phiF`, `dirHi`): the same per tick, and pistons facing
  `-X` in states 2, 3 after a tick were in states 1, 2 before.
* `Lemmas/Fwd.lean`: forward cells ≤ `PL` × (`+X` pistons in state 1 + `-X` pistons in state 3).
* `Counting3.lean`: the run-level arithmetic.

### Push limit 1, X-facing pistons: no flyer (`Formal/PL1/NoFlyer.lean`)

`FF.pl1_xonly_speed0`: at push limit 1, from a well-formed state in which every piston faces
`+X` or `-X`, every run under every oracle keeps the rearmost X within a constant of its start
(speed 0). So a push limit 1 flyer, if one exists, needs a piston facing sideways.

Why: at push limit 1 every move carries one block one step into an empty cell. With only
X-facing pistons nothing moves sideways, so each row along X keeps its blocks in the same order
forever, and a block can only be moved forward by the block just behind it in its row (a `+X`
piston pushing it) or by the block just ahead of it (a sticky `-X` piston pulling it). Call a
`+X` piston `P`, a sticky `-X` piston `Q`, anything else `O`. If a row contains an `O` (an
observer, redstone block, end rod, slime, a `-X` normal piston...), some block of that row has
no possible forward mover (`PL1/Chain.lean`, `chain_stuck`): following the movers from the `O`
backwards gives a chain of `P`s down to the rear block, which needs a `Q` ahead of it, or
forwards a chain of `Q`s up to the front block, which needs a `P` behind it. That block never
moves forward. Otherwise every block is a piston: there is no power source, and then
(`NoPower.lean`, `noPow_bounded`, any push limit) every extension uses up an angry token, which
cannot be renewed without power, so the run makes at most `2K` moves.

* `PL1/Lane.lean`: relabellings (blocks mapped one-to-one, keeping kind, facing, stickiness,
  row and order in the row, hence rank), and `Rel` (relabelling + every forward move had a
  possible mover); `Rel` is transitive.
* `PL1/Turn.lean`: every piston turn at push limit 1 with X-facing pistons is a `Rel`.
* `PL1/NoFlyer.lean`: ticks and runs (`tick_rel`, `stateAt_rel`) and the theorems.

`FF.pl1_flyer_needs` (`PL1/Needs.lean`): at push limit 1 (pistons facing any way) a machine has
speed 0 under every order unless it contains a `+X` piston (else the front layer never
advances), a sticky `-X` piston (else the rear layer never advances: a rear block can only be
pulled forward), a piston facing sideways (above) and a power source (end rod, redstone block or
observer). `FF.pl1_needs_two_side_rows` (`PL1/SideRow.lean`): a sideways piston facing `e` only
moves blocks between the rows `+e` and `+2e` from its own, so if all sideways pistons lie in one
row, that row keeps its blocks in order forever, contains an `O` block (a sideways piston), and
has a block that never advances; so the sideways pistons must lie in at least two rows.
`FF.pl1_needs_side_reach` (`PL1/SideReach.lean`) strengthens this: if no sideways piston at `p`
facing `e` has a sideways piston in the row of `p + e` or of `p + 2e`, sideways pistons never
change rows, their rows never gain or lose a block, and one of them has a block that never
advances. `FF.pl1_outside_closure` (`PL1/SideClosure.lean`) allows sideways pistons that move each
other: take a set `T` of rows closed under steps of 1 and 2 along every sideways facing in use and
containing every sideways piston's push/pull rows; then rows outside `T` never change. Corollaries:
`FF.pl1_one_side_direction` (all sideways pistons face one way) and, stronger,
`FF.pl1_needs_opposite`: if no two sideways pistons face opposite directions, pick signs so that
every facing raises `±y ± z` by one; the sideways piston with the least `±y ± z` lies outside the
closure of the rows strictly above the sideways pistons, so its row is stuck. A PL1 flyer needs
sideways pistons facing opposite ways. `PL1/SidePlanes.lean` allows the facings to depend on the
row (`FOK`); corollary `FF.pl1_planes`: with no `±Z` sideways pistons, blocks never change Z
plane, so the opposite pair must share a Z plane. Open: whether such a machine can fly. With sideways pistons blocks change rows, so the
row-order argument no longer applies.

`FF.pl2_flyer_needs` (`PL2/Needs.lean`): at push limit 2 (or 1) a machine has speed 0 under every
order unless it has a `+X` piston, a sticky `-X` piston and a power source. The key fact
(`push_ahead`, `pull_behind`): at push limit at most 2, slime and honey cannot drag a block from
the pusher's own layer, so a push along `+X` moves only blocks ahead of the pusher and a pull by
a `-X` piston only blocks at least two cells behind it. Hence the rearmost layer advances only
by pulls of sticky `-X` pistons and the frontmost only by pushes of `+X` pistons. The same holds
at any push limit without slime or honey (`noGlue_flyer_needs`). Reusable:
`mem_expand` (what one closure step can add), `closure_inv`, `discover_bound`, and `ext_body`,
`retract_body` (`Lemmas/Count.lean`: the blocks after a push or pull).

`FF.rows_need_Q` (`PL2/Rows.lean`): at any push limit, with only X-facing pistons and no slime
or honey, rows keep their order (`relabel_shift`: any move along X closed under occupied
destinations is a relabelling) and a pull moves a single block, so a row's rear block can only
be pulled by the row's second block, a sticky `-X` piston two cells ahead. If some row's second
block is anything else, its rear block never advances. `FF.rows_need_P`: likewise the front block
of a row can only be pushed, as the end of an unbroken run (`push_run`), by a `+X` piston at most
`PL` blocks behind it in the row.

### The push limit 1 move law, any facings (`Formal/PL1/Move.lean`)

`FF.turn_step1`: at push limit 1, from a well-formed state, one piston turn either moves no
block (`Same`: every cell keeps whether it holds a block, arms not counted, and the block keeps
its kind and facing) or moves exactly one block `r` one cell along some direction `e` into a cell
without a block (`OneMove`), and then either the piston at `r - e` faces `e` and is extending
(state 0: a push) or the sticky piston at `r + 2e` faces `-e` and is retracting (state 2: a pull).
`FF.stateAt_steps1`: under every oracle, the state at any time is reached from the start by a
chain of such steps (`Steps1`). `OneMove.forward`: with sideways pistons too, a block moves
forward only by the `+X` piston just behind it or the sticky `-X` piston two cells ahead.
Unlike `PL1/Turn.lean` nothing is assumed about the facings, so this is the base for any argument
about the remaining PL1 case.

**Why the remaining PL1 case needs more than movement.** A Java Edition PL1 flying machine
exists (github.com/mjtb49/Push-Limit-One-Flying-Machines): a universal constructor whose arm
moves every block one at a time by installing, firing and removing pistons. Its moves obey the
same law (one block, one cell; push from behind, pull from two ahead). All of its primitives
work in our simulator at PL1, under every tested seed and phase
([gadget tests](../flyers/WIP/experiments/pl1_constructor_20261202/README.md)). And in the
*move game* (the move law with power, timing and arms relaxed; a sticky piston may leave a pushed
block, which the simulator allows when the block is immovable at the retraction, e.g. a piston
that is firing) five blocks already fly: a `+X` piston, a sticky `-X` piston, a sticky `+Y`, a
sticky `-Y` and an observer, 13 moves per +1
([move game](../flyers/WIP/experiments/pl1_constructor_20261202/movegame/README.md)), and this
skeleton runs in the real simulator when its 17 pulses per period are injected from outside
(20/20 seeds and phases, 3 periods, [skeleton](../flyers/WIP/experiments/pl1_constructor_20261202/skeleton/README.md)).
`FF.pl1_five_blocks` (`PL1/Five.lean`): fewer than five blocks never fly, so the Lean conditions
are tight for movement. So the
row/closure arguments cannot finish the PL1 question: an impossibility proof must use power and
timing, and a PL1 flyer may well exist.

### A verified flyer: push limit 3 (`Formal/Flyers/PL3.lean`)

`FF.compactSlime_flies`: the bank's 6-block `compact_slime` flyer, under **every** oracle,
never errs and moves its rearmost block forward by at least one every 6 ticks, forever
(1.67 bps). So flyers exist at PL3 in this model, and the speed bounds above are not vacuous.

How: a tick commutes with translating the flyer by whole chunks (`Formal/Shift/Sim.lean`:
`run_tr`, with the oracle conjugated). `Formal/Verify.lean` enumerates every outcome of a tick
(every chunk order, every candidate order at every chunk turn; `tick_mem_allTicks`) and turns
"closed set of states up to translation + every `P`-tick run advances" into the infinite-run
statement (`flies_of_check`). The finite check (96 states) is done by `native_decide`, so this
one theorem also trusts Lean's compiler (`#print axioms` lists the three `native_decide`
axioms besides the standard ones). The same machinery would verify a PL2 flyer if one is found.

**What "well-formed" covers.** `Wf` ([Formal/Inv.lean](Formal/Inv.lean)): piston lists belong
to nonmoving pistons in state 1 or 3 and hold moving blocks, no cell is in two lists, only
retracted pistons move, arms never move, a piston with its arm out has its arm in front, and two
such pistons never share the arm cell. Plus `ListsOK`: lists have at most `PL` cells and no
duplicates. Proven: every buildable state (nothing moving, no lists, every piston retracted or
extended with its own arm) is well-formed, and every tick keeps both, for every oracle, so every
state reachable from a buildable one is covered. Diagnostic (`replay --wf`, not a proof): the
start states of all 118 bank flyers are well-formed.

Speed is measured as in the research tools: the minimum X over all blocks, arms included.
Results are about the simulator, not Bedrock.

### How the proof goes

1. A successful push or pull moves at most `PL` occupied, movable cells, closed under
   destinations and adhesion (`Lemmas/Discover`, `Lemmas/Closure`).
2. What each piston action does to every cell and list (`Lemmas/Move*`, `Lemmas/Actions`).
3. On a well-formed state every action succeeds and keeps `Wf` (`Lemmas/WfExt`, `Lemmas/WfOther`).
   Other frozen pistons (nonmoving, state 1-3) are untouched; at the acting cell a state-1
   piston goes to state 2 and a state-3 piston was in state 2 (`Lemmas/Turn`).
4. Each action keeps the number `N` of non-arm blocks and raises the sum `Φ` of their X by at
   most the number of blocks it moved (`Lemmas/Count`).
5. A tick visits every cell at most once and every frozen piston exactly once. So after a
   tick, `Φ` has risen by at most the number of cells in piston lists, every state-1 piston is
   in state 2, and every state-3 piston was in state 2 (`Lemmas/TickPrelude`, `Lemmas/Tick`).
6. In one state: listed cells ≤ `PL` × (pistons in state 1 or 3), and listed cells plus pistons
   in states 1, 2, 3 ≤ `N` (`Lemmas/Static`).
7. Summing over the run: each push or pull keeps its piston frozen for about 1.5 ticks, which
   gives `(2·PL + 3)·(blocks moved) ≤ 2·PL·N·(t + 1)`. Min X ≤ Φ / N then gives the bound
   (`Theorems`, `SpeedBound`).

No `sorry`; `#print axioms FF.speed_bound` lists only `propext`, `Classical.choice`, `Quot.sound`.

## Files

| File | Contents |
| --- | --- |
| `Formal/Basic.lean` | positions, chunks, directions, block kinds, blocks, the 16-bit cell encoding |
| `Formal/Sim.lean` | the semantics: power stage, angry clearing, discovery, piston actions, `tick`, `run` |
| `Formal/Speed.lean` | speed statements (`AlwaysAtMost`, `CanBeFasterThan`) |
| `Formal/Inv.lean` | the invariant `Wf` and buildable states |
| `Formal/Lemmas/*.lean` | the proof layers above |
| `Formal/Theorems.lean`, `Formal/SpeedBound.lean` | the run-level argument and the main results |
| `Formal/SpeedRest.lean`, `Formal/SpeedFwd.lean`, `Formal/Counting*.lean` | the rest bound and the forward bound |
| `Formal/NoPower.lean`, `Formal/PowerCount.lean`, `Formal/PowerTick.lean`, `Formal/PulseTwo.lean`, `Formal/KindPreserve.lean`, `Formal/SpeedPower.lean`, `Formal/SpeedObs.lean`, `Formal/PL1/*.lean` | no power source => bounded run; one powered piston per pulse; one extension per pulse over a run; observers pulse at most every other stage; kinds preserved; observer-powered speed bounds; no PL1 flyer with X-facing pistons only; the PL1 move law (`PL1/Move.lean`) |
| `Formal/Shift/*.lean`, `Formal/Verify.lean`, `Formal/Flyers/PL3.lean` | translation, the all-orders check, the verified PL3 flyer |
| `Formal/Replay.lean`, `Main.lean` | test harness: replays Rust traces through `FF.tick`; `--wf` diagnostic |

## Randomness

Rust shuffles the chunk order and each chunk's pistons with a seeded RNG. The Lean model has
no RNG: a `TickOracle` supplies both orders (any permutations, possibly depending on the current
state), and `run` takes one oracle per tick. A theorem for all oracles holds for every order.

## Checking the model against Rust

The model is only meaningful if it is the same function as `sim.rs`. The replay check runs the
Rust simulator, records its chunk order and which pistons acted in which order, replays those
orders in Lean, and compares the full state (every cell and every piston list).

```sh
# from the repository root
cargo build --release --manifest-path tools/Cargo.toml --target-dir target --bin lean-replay-export
(cd formal && lake build)
sh formal/replay_check.sh          # 9 bank flyers x 1000 ticks + 4 low-push-limit runs
./target/release/lean-replay-export FLYER 1000 trace.txt 10
./formal/.lake/build/bin/replay trace.txt       # OK / MISMATCH with the first difference
./formal/.lake/build/bin/replay --wf trace.txt  # is the start state well-formed? (diagnostic)
```

`lean-replay-export`'s last argument (here 10) records the state every 10 ticks; use 1 to
localise a mismatch to one tick. `PUSH_LIMIT=n` overrides the flyer's push limit. Rerun the
check after any change to `Formal/Sim.lean`.

## Faithfulness notes

See the module docstring of `Formal/Sim.lean`. In short (argued there and confirmed by the replay
check, not proven in Lean):
* Rust's per-chunk piston index is replaced by reading the world (the same set of positions);
* discovery is defined as a closure instead of Rust's early-exit search (the same result);
* coordinates are unbounded integers (Rust's `i64` overflow cases cannot arise in real flyers);
* the prescribed-move test harness, tick report counters and disk layout are not modelled.
