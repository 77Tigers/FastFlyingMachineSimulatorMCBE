# PL1 power and timing: rule facts and theory (2026-12-02)

Items refer to [CHECKLIST.md](CHECKLIST.md). Section 0 is read off `src/sim.rs` (line numbers of
the current file) and agrees with the Lean model `formal/Formal/Sim.lean` (`pistonTurn`, `tick`).
Section 1 is paper theory. Each claim is marked **proved** (a complete argument here, not yet
in Lean), **sketch**, or **open**.

## 0. Rule facts

**0.1 Piston life cycle** (`tick_inner`, sim.rs 482-518; Lean `pistonTurn`). In its turn, a
nonmoving piston in

* state 0 extends if it is powered at this tick's power stage or angry (state 1; the pushed
  block, if any, is `moving`);
* state 1 finishes (state 2, the pushed block stops moving), with **no power check**;
* state 2 retracts if it is unpowered at this tick's stage (state 3; the arm is deleted and a
  sticky piston pulls the block two cells ahead); a powered state 2 piston does nothing;
* state 3 finishes (state 0).

So a piston that extends in tick `t` finishes in `t+1`, retracts in the first tick `s >= t+2`
whose power stage leaves it unpowered, finishes in `s+1` and can extend again from `s+2 >= t+4`.
**A cycle takes at least 4 ticks.** Power at stage `t+1` is irrelevant. **A one-stage pulse at
stage t means: extend at t, retract at t+2.**

**0.2 Holds and drops.** A sticky piston that pushed block `b` at tick `t` pulls, at its
retraction tick `s`, whatever is at `p+2f` then: nothing (a drop), a moving or immovable block
(piston in state 1-3, arm: a drop; the retraction still happens, sim.rs 1047-1055), glazed
terracotta (ignored, a drop), `b` (pulled back), or another block `c` (pulled instead). A hold is
power at stages `t+2 .. s-1`, one per stage. The skeleton's drops (`skeleton/README.md`) use
exactly one hold stage: power at stages `t` and `t+2`, while the pushed block (a piston) is
fired at `t+2`, so at `t+3` it is in state 1 and immovable.

**0.3 Observers** (sim.rs 694-703, 825-886). A moved observer is placed `moving` and unpowered.
Its move finishes in its mover's next turn (tick `t+1` for a move started at `t`), and then it
is `powered`. At the next power stage (`t+2`) a powered, *stationary* observer soft-powers the
piston directly in front of it if that piston is stationary and does not face the observer
(pistons skip the neighbour in their own front), or hard-powers the solid block in front of it.
Then every observer is turned off, moving or not. So **an observer moved at tick t can fire a
piston at tick t+2**, one piston (or one solid block). The pulse is lost if the observer is
moving again at stage `t+2` (moved a second time in tick `t+1`, after finishing).

**0.4 Permanent sources** (sim.rs 843-875). A stationary rod or redstone block soft-powers every
adjacent stationary piston that does not face it, at every stage. A moving source powers
nothing: a source pushed at tick `t` is off at stage `t+1` and on from its new cell at `t+2`.
A powered state-2 piston never retracts, and pistons in states 1-3 are immovable, so a piston
held by a stationary source is released only by moving the source (or by being... nothing
else: it cannot be moved). A rod also hard-powers the solid it faces.

**0.5 Hard power** (sim.rs 826-858, `is_solid` 264). A rod or powered observer hard-powers the
*stationary* solid block (slime, honey, smooth stone, glazed terracotta) it faces; that block
powers every adjacent stationary piston that does not face it. Fan-out: at most 5 pistons per
pulse. Slime and honey stick to every movable neighbour except terracotta and each other, so at
PL1 they can be moved only when no movable neighbour touches them. Smooth stone is the clean
fan-out block.

**0.6 Angry pistons.** A failed extension sets `angry` (state stays 0). The clearing pass (sim.rs
321-334) clears `angry` on every nonmoving unpowered piston. A state-0 angry piston extends with
no power. Since a piston is angry only after a failed powered attempt, the only way to act with
no power at all is the exception: a piston that is **moving** at the clearing pass keeps
`angry`; if its move finishes during this tick before its own chunk's turn starts, it is a
candidate there and extends unpowered (test `angry_moved_piston_can_activate_after_movement_finishes`).
**Within one chunk this is impossible:** the candidates are read when the chunk's turn starts
(sim.rs 424-430, Lean `candidates`), the piston is still moving then (its mover acts during that
turn), so it is skipped, and next tick its `angry` is cleared unless it is powered. Across a
chunk boundary it depends on the chunk order, so an adversarial order removes it. It is
irrelevant for "every order" and usable only for one fixed order near a chunk boundary.

## 1. Theory

### 1.1 Cycle lemma (proved, from 0.1-0.2)

One cycle of piston `p` (facing `f`) moves at most two blocks: at its extension the block at
`p+f` to `p+2f`, at its retraction (sticky only) the block at `p+2f` to `p+f`. The possible
outcomes:

| case | needs | net effect |
| --- | --- | --- |
| push only | plain piston, or sticky with a drop | `b` +f |
| push and pull back | sticky, `b` still at `p+2f` | 0 |
| pull only | sticky, nothing at `p+f` at extension | `c` -f |
| push `b`, pull `c != b` | sticky, `b` left `p+2f` and `c` arrived before the retraction | `b` +f, `c` -f |
| nothing | | 0 |

### 1.2 Net +X bound (proved)

Each X-facing cycle changes the total X coordinate `ΣX` of the blocks by at most +1: a `+X`
piston adds +1 by pushing and -1 by pulling, a `-X` sticky piston -1 by pushing and +1 by
pulling, and the table above has at most one of each per cycle. Sideways cycles do not change
`ΣX`. A machine of `N` blocks that advances one cell needs `ΣX` to grow by `N`, so it needs
**at least N X-cycles per cell**, each with its own power (1.3).

### 1.3 Pulse accounting (proved; Lean: `card_powered_le_pulses`, `turn_new_pulse`)

Assume the only power is observers and nothing is hard-powered (no rods, redstone blocks or
solid fan-out). By 0.1 and 0.6 every extension (in one chunk) needs its piston powered at that
stage, and every hold stage needs power too. By 0.3 a powered observer powers one piston, and an
observer is powered once per finished move. One cycle moves at most two blocks, so it creates
at most two pulses. Over a period, with `C` cycles, `H` hold stages and `M_O` observer moves:

    C + H  <=  usable pulses  <=  M_O  <=  2 * (cycles that move an observer).

Split the cycles into `a` (move two observers or one observer twice), `b` (move one observer
once) and `z` (move no observer). Then `C + H <= 2a + b`, i.e.

    a  >=  z + H.

**Every cycle that moves no observer, and every hold stage, must be paid for by a cycle that
moves observers twice.** With fan-out (0.5), replace `2a + b` by `5(2a + b)`; with permanent
sources the count changes (1.8).

### 1.4 Shuttles (proved for the no-hold case)

A cycle that moves observers twice without a hold is "push `o` and pull `o` back" (1.1: without
a drop the pulled block is the pushed one), a **shuttle**: net effect 0. Geometry: sticky piston
`S` facing `f`, observer at `S+f` facing `g`. Pulses: the push finishes at `t+1`, so at stage
`t+2` the observer (at `S+2f`) fires the piston at `S+2f+g`; it retracts at `t+2` (needs `S`
unpowered then), finishes at `t+3`, and at stage `t+4` the observer (back at `S+f`) fires the
piston at `S+f+g`. `g = -f` is useless (the observer would face `S`'s own arm/front, which `S`
ignores) and `g = f` fires cells `S+3f` and `S+2f` (the second is empty after the pull). So the
useful shuttle has `g ⊥ f` and **fires two neighbouring cells, 2 ticks apart, per input pulse**,
and can repeat every 4 ticks (0.1). A shuttle is never its own target (`S ∉ {S+f+g, S+2f+g}`),
but two shuttles can feed each other (a clock): per 8 ticks that clock spends 2 pulses and makes
4, so it has 2 spare pulses per 8 ticks at fixed cells next to it.

### 1.5-1.6 The power budget does not forbid PL1 flyers (sketch)

1.3 is the only counting constraint, and shuttles satisfy it with room to spare: a carried clock
of 4 blocks (2 sticky pistons, 2 observers) supplies a spare pulse every 4 ticks, and every
carrying move of one of its observers is one more pulse (0.3). Carrying the clock costs at least
4 X-cycles per cell (1.2), plus sideways moves, plus holds, so about 10-20 pulses per cell, while
the clock alone makes about `T/4` spare pulses in a period of `T` ticks; the 5-block skeleton
already has `T = 44`. So **counting cannot prove impossibility** (this was the hope of 1.6), and
the difficulty is geometric: the spare pulses come out at fixed cells next to the clock, while
the skeleton's pistons move relative to it during a period. The constraints a design must meet:

1. every extension and hold stage has a pulse at the right cell at the right stage (0.3: an
   observer moved at `t` fires at `t+2`);
2. a shuttle's piston is unpowered at `t+2` (or the observer is not pulled back);
3. a carried observer is not moved again in the tick its move finishes (or its pulse is lost);
4. pistons in states 1-3 cannot be carried, so a shuttle cannot fire while it is being moved.

### 1.7 Fan-out (sketch)

A smooth stone in front of an observer fires up to 5 pistons per pulse (0.5), so the budget gets
better by a factor of up to 5, at the price of one more carried non-piston block. The movement
searches (`movegame/README.md`) found no small skeleton that carries a second non-piston block,
so fan-out needs a larger skeleton just like shuttles do.

### 1.8 Permanent sources (sketch)

A stationary redstone block keeps its neighbours powered, so a piston next to it extends once
and stays extended (0.4). Power changes only when the source moves (off for one stage, then on
at the new cell). Each source move is one cycle and changes the powered set of up to 10 pistons
(5 neighbours of the old cell, 5 of the new). This makes power a function of the geometry: the
machine's state after each tick is determined by where the sources are. Such a machine needs
pistons that are powered at their extension and unpowered two ticks later, so every useful
piston must be next to a source at one stage and not next to it (or the source moving) at a later
stage: each cycle of such a piston needs a source move nearby. With `r` sources and `C` cycles,
`C <= 10 * (source moves)` and each source move is itself a cycle. So the budget is positive in
principle (one source move can release or fire up to 10 pistons). Open: a concrete layout.

### 1.9 Verdict on impossibility via counting

Negative: no counting argument separates PL1 from the existing primitives (1.5-1.8). An
impossibility proof, if PL1 flyers do not exist, has to use geometry and timing together
(which cell a pulse reaches, and when). The evidence (Java PL1 flyer, all primitives working
here, a 5-block movement skeleton, a first carried pulse) points to existence.

### 1.13 Adversarial drops (proved for one drop; open for all drops at once)

**Claim.** Let a sticky piston `p` push block `b` at tick `t`, and let `p` be unpowered at stage
`t+2`. Then there is an update order under which `p` pulls `b` straight back at tick `t+2`.

*Proof.* `b` is `moving` from tick `t` until `p`'s turn in tick `t+1` (0.1), so no piston moves
it before then (moving blocks are immovable). In tick `t+1` put `p` after every piston that could
move `b` (those whose front or two-ahead cell is `b`'s cell; they either act before `b` stops
moving and fail on it, or do not touch it). In tick `t+2` put `p` first in the first chunk. Then
between `p`'s finish and its retraction no piston touches `b`. `b` cannot act on its own either:
if `b` is a piston, it was moving at stage `t+1` (no power, 0.3) and its own turn in `t+1` came
while it was moving or before `p`'s finish, so it is still in state 0 at `p`'s turn in `t+2`,
hence movable. `p` is in state 2 and unpowered at stage `t+2`, so it retracts and pulls `b` back
(if `b` is not glazed terracotta). ∎

**Consequence.** Under the every-order definition, a drop by a sticky piston needs a hold (power
at stage `t+2` as well), a plain piston, or glazed terracotta. Each hold costs one more pulse,
which is why the skeleton needs 17 pulses for 13 moves. The claim breaks one drop at a time; a
single order that breaks every unheld drop of a machine at once needs the "before/after"
constraints of different drops to be consistent within each tick, which can fail (open).

### 1.10 Drops are necessary for five blocks (strict game, any box)

**Claim.** In the strict move game (no drops: `P` only pushes, sticky `Q`, `U`, `D` only pull)
the five blocks `P Q U D O` never reach their shape shifted by `+1` in X, in any box.
(**Lean: `strict_no_advance`, `formal/Formal/PL1/MoveStrict.lean`**, proved; the searches only
covered boxes up to 5 x 4.)

*Proof.* Strict moves: `P` pushes `x+1`, `Q` pulls `x+1`, `U` pulls `y-1`, `D` pulls `y+1`; only
the target moves, one cell, into an empty cell.

1. x never decreases and ends at `x+1`, so every block is X-moved at least once, and every
   intermediate x is `x0` or `x0+1`.
2. `U` is Y-moved only by `D` (`+1`), so `y_U` is non-decreasing with equal ends: constant.
   Likewise `y_D`.
3. Lane `y_U` gains or loses members only through `D` pulls (`y_D-2 -> y_D-1`; `U` pulls stay
   in `y_U+2 -> y_U+1`). Depending on `y_D - y_U` these only add, only remove, or never touch
   lane `y_U`; equal ends force no change at all: lane `y_U` keeps its members.
4. `U`'s X move is by `P` (directly behind) or `Q` (two ahead), so that piston is in lane `y_U`
   at that moment, hence always (3). `P` is X-moved only by `Q`, so if `P` is in the lane then
   `Q` is too, and conversely when `U` is moved by `Q`, `P`'s X move by `Q` puts `P` in the lane.
   So `P`, `Q`, `U` share lane `y_U` throughout.
5. In a lane with fixed members, the x order of any two members never changes (a move goes one
   cell into an empty cell).
6. At `P`'s X move (`Q` pulls it): `x_Q = x_P + 2` with `x_P + 1` empty, so `U` is not strictly
   between `P` and `Q`. At `U`'s X move: by `P`, `x_U = x_P + 1 < x_Q` (as `x_Q > x_P` and
   `x_Q != x_P + 1`); by `Q`, `x_P < x_Q - 2 = x_U` (as `x_Q - 1` is empty and `x_Q - 2` is
   `U`'s). Either way `U` is strictly between `P` and `Q`: contradiction with 5. ∎

(Shorter form of 4-6: once a lane has fixed members, "pushed by the member just before it" and
"pulled by the member just after it" are static relations of the fixed order, so `chain_stuck`
applies verbatim: `U` needs `P` just before it or `Q` just after it, `P` needs `Q` just after
it, so `P Q` are consecutive and `U` has neither neighbour.)

**Plain sideways pistons (five blocks).** The same holds with `u`/`d` (plain) in place of
`U`/`D`: if the two sideways pistons move targets the same Y way (sticky `U` + plain `d`: all
-Y; plain `u` + sticky `D`: all +Y), no Y move can happen at all (y monotone, equal ends), so
every lane keeps its members; if they move targets opposite ways (both plain), it is the mirror
image of the sticky proof. Then steps 4-6 apply. **Lean: `strict_no_advance2 stU stD`
(`PL1/MoveStrict2.lean`), all four sticky/plain choices for the sideways pistons in one proof:
`U` is Y-moved only by `D`, always the way `stD` sets, so rows are monotone with equal ends.**

So with these five kinds, drops (sticky pushes that leave the block) are necessary, and 1.13
says that under every order each unheld drop can be undone. The general strict case (plain
sideways pistons `u`/`d`, several pistons of each facing, Z pistons) is still open: with a
plain `d` the lane of `U` can change by pushes, so step 3 needs a different potential.
An extremal-lane attempt fails: the top lane `Y*` can lose members to a sticky `+Y` piston at
`Y* - 2` (it pulls `Y* -> Y* - 1`) and gain them from a plain `+Y` piston at `Y* - 2`, so no lane
is monotone in general. What is needed is a lane with fixed members that holds a non-`P`/`Q`
block; then `chain_stuck` finishes as above.

### 1.11, 1.12

* **1.11 six-block lower bound:** open. With 5 blocks the power source is a single observer `w`
  (or a redstone block / rod). The power bound gives only `5 * PL * (N-K) / N = 1` bps for
  `N = 5, K = 4` (observer power), so speed alone does not exclude it. Counting allows it too:
  a sticky shuttle of `w` turns 1 pulse into 2 (1.4). A proof needs the geometry: the observer
  faces one fixed direction, so its pulses land on the cells `w + f` along its path, and with
  only four pistons each of those cells must hold the right piston at the right stage.
* **1.12 speed bounds (done, Lean):** forward bound 2 bps at PL1 (`pl1_bound`); for machines
  powered only by observers (no rod, redstone or solid block) **1.5 bps at PL1**
  (`pl1_obs_bound2`), 2.7 at PL2, 3.65 at PL3 (`formal/Formal/SpeedObs.lean`). The power side is
  `5 * PL * (N - K) / N`: one extension needs one pulse (`restPw`), pulses sit on non-pistons,
  and an observer never pulses at two consecutive stages (`stateAt_pulses_two`).

### 1.14 Observer-powered PL1 machines: at most 1 bps (**Lean: `pl1_obs_one`**, `formal/Formal/SpeedObsPL1.lean`)

**Claim.** A PL1 machine with `K` pistons, `O` observers, `G` other non-pistons
(`N = K + O + G`), no rod, no redstone block and no solid block, goes at most

    v <= min( 2.5 K / (2N - O),  5 O / (2N - O) )  <=  1 bps.

*Proof (per cell of progress, long-run averages; bounded start-up terms dropped).* At PL1 every
move carries exactly one block one cell, so the X sum of the blocks changes by (forward moves) -
(backward moves) exactly. Write `fk, bk` for forward/backward moves of pistons, `fo, bo, so` for
forward/backward/sideways moves of observers, `fg, bg` for the others. Per cell of progress:
`fk - bk = K`, `fo - bo = O`, `fg - bg = G`.

* A cycle (one extension and the retraction after it) makes at most two moves, and at most one
  of them is forward (an X piston pushes one way and pulls the other; a sideways cycle makes no
  X move). Split the cycles into `Cf` with a forward move (`Cf = fk + fo + fg`) and `C0`
  without; a `Cf` cycle has at most one other move, which is backward or nothing.
* Every extension needs a powered piston or an angry token (`restPw`), and without rods,
  redstone and solids each pulse powers one piston (`card_powered_le_pulses`), and each pulse
  comes from one finished observer move (`tick_pulses_sub`). So
  `fo + bo + so >= C = Cf + C0` (holds only add demand).
* Observer moves outside the forward moves: `bo + so <= x + 2 C0`, where `x <= bo` counts the
  `Cf` cycles whose second move carries an observer.

Then `O + 2bo + so >= K + bk + G + bg + O + bo + C0`, so `bo + so >= K + G + bk + bg + C0`,
hence `x + C0 >= K + G` and

    C = Cf + C0 >= K + G + O + bo + C0 >= N + x + C0 >= N + K + G = 2N - O.

Time: a piston completes a cycle in at least 4 ticks, so `T K / 4 >= C`; an observer pulses at
most every other stage (`stateAt_pulses_two`), so `T O / 2 >= C`. With `v = 10 / T` this is the
claim; with `G = 0`, `k = K/N`: `min(2.5k/(1+k), 5(1-k)/(1+k))`, which peaks at `k = 2/3`
with value exactly 1. ∎

The intuition: every block needs one forward move per cell, each costing a cycle, each cycle
costing a pulse; only observer moves make pulses, so the pulses for the `K` piston moves must
come from extra observer shuttles, each again a cycle. Fan-out through solids (one pulse, up to
5 pistons) or permanent sources break the second bullet; they are where a fast PL1 flyer would
have to get its power. Lean: `pl1_obs_one` (via the per-move route below; the other blocks `G`
are counted with the non-observers, and the proof uses `ψ >= (N + K) minX`, since
`2N - O >= N + K`).

**Lean route for 1.14 (per move, no cycle pairing needed).** Let `Ψ = 2 Φ_K + 2 Φ_G + Φ_O`
(X sums by kind) and give each move `m` the cost `c(m) = ΔΨ(m) + [m moves an observer]`:
forward non-observer 2, forward observer 2, backward non-observer -2, backward observer 0,
sideways observer 1, sideways non-observer 0. The cost bound depends only on the mover:
a `+X` piston's push costs <= 2 and its pull <= 0, a `-X` piston's push <= 0 and pull <= 2, a
sideways piston's push and pull <= 1 each. So per tick

    Ψ(t+1) - Ψ(t) + obsMoves(t) <= 2 nSD1(+X) + 2 nSD3(-X) + Σ_{d sideways} (nSD1 d + nSD3 d)

(counts at `t+1`), and the right side sums over a run to at most 2 per extension (the `hiD`
chain `bn(t+1) + cn(t+1) <= an(t) + bn(t)` exists per direction). With pulses(t+1) <=
obsMoves(t) (`PulseTwo.lean`) and extensions(t+1) <= pulses(t) + tokens (`restPw`):
`Ψ(T) - Ψ(0) <= Σ extensions + const`, then extensions per tick <= K/4 (rest) and <= (N-K)/2
(pairs), and `Ψ >= (2N - O) minX`. New Lean needed: the per-turn ledger of `Ψ` (exact for
observers, i.e. a lower bound on their backward moves too) and `obsMoves`.

**Other push limits.** The same weights give, at push limit `PL` (a move carries up to `PL`
blocks, so a cycle's cost is at most `2 PL`): `ΔΨ <= (2 PL - 1) C`, hence
`v <= 10 (2PL - 1) min(K/4, O/2) / (N + K)`: 1 bps at PL1 but 3 at PL2, worse than the Lean
2.7 of `pl2_obs_bound2`. The argument is sharp only at PL1, where every move carries exactly one
block and the X ledger is exact.
Combined with the forward bound `10 PL K / (PL K + 4N)` (which rises with the piston share
while `5 (2PL - 1)(N - K)/(N + K)` falls) it does improve PL2 and PL3 a little: **Lean
`pl2_obs_bound3` (2.61 bps, exact crossing 2.604 at `k^2 + k = 6/5`) and `pl3_obs_bound3`
(3.6 bps, exact 3.596 at `21k^2 + 11k = 20`)**, `formal/Formal/SpeedObsPL2.lean`, with
`tick_cost_pl` (`ObsCostPL.lean`) and `speed_bound_obsW` (any push limit).

**Period budget (lead for 1.11).** Over one period of an observer-powered PL1 flyer (same shape,
shifted +1) every chain closes: tokens and piston states return, each piston extends as often as
it retracts. Summing the per-tick ledger: `ΔΨ = 2N - O` (every block moves +1), the cost sum is
at most `2A` (`A` = extensions in the period), and `A <= pulses <= obsMoves`. So

    2N - O + obsMoves <= 2A,   A <= obsMoves,   hence   2N - O <= A <= obsMoves <= 2A - (2N - O).

Every period needs at least `2N - O` extensions and as many observer moves, and an observer
pulses at most every other stage, so the period is at least `2(2N - O)/O` ticks. For the 5-block
case (P, Q, U, D, one observer): **at least 9 extensions and 9 moves of the single observer per
period** (net +1), with at least 4 more moves for the non-observers' +4: at least 13 moves, the
relaxed move game's minimum, with no slack (`obsMoves = 9`, `A = 9` would force `2A - 9 = 9`:
every cycle at full cost 2 and every observer move followed by an extension). Period >= 18 ticks.
To close 1.11 for observer power: show the single observer cannot be moved 9 times per period
while each of its pulses lands on a piston ready to extend.

### 1.15 One observer is not enough at PL1 (**Lean: `pl1_one_obs_no_flight`**, `PL1/OneObserver.lean` + `PL1/TokenOracle.lean`; every order)

**Claim.** At push limit 1, take a machine whose only power block is a single observer `O` (`ObsPowered`: no
rod, redstone block, solid or glue; any number of pistons and other blocks), and a run in which no
extension is fired by an angry token alone (*token-free*: true when all pistons stay in one
chunk, see step 1). Then the minimum X of the non-observer blocks rises by at most `K + 1` over
the whole run. So the machine never flies; in particular no 5-block (P, Q, U, D, O) flyer with
observer power exists in one chunk.

Proof, from the semantics in `formal/Formal/Sim.lean`:

1. **Every extension is powered in its own tick.** `pistonTurn` extends a state-0 piston `S`
   if it is powered or angry. `clearAngry` removes the anger of every nonmoving unpowered
   piston at the start of the tick, so anger survives unpowered only on a *moving* `S`. A
   moving `S` is not among its chunk's `candidates` (read when the chunk turn starts), and its
   mover finishes it only in its own turn, so within one chunk `S` gets no turn that tick, and
   at the next tick it is nonmoving and loses the anger unless powered. Hence in one chunk
   every extension at tick `t` has `S ∈ pw(t)`.
2. **At most one powered piston per tick.** `pistonPowered` with no rods, redstone or solids:
   a pulsing, nonmoving observer powers only the piston at `O + O.dir`. One observer, at most
   one pending pulse, so `|pw(t)| <= 1` and **extensions(t) <= pulses(t)**.
3. **No extension ever pushes the observer.** `pistonPowered` needs the powering neighbour at
   `S + e` with `e != d` (`d` = `S`'s facing): an observer directly in front of a piston
   cannot power it. If `S` extends at tick `t` pushing `O`, then `O` was at `S + d` at `S`'s turn
   and also at the power stage (a block moved earlier in the tick is moving, hence immovable,
   and the push would fail). So `O` did not power `S`, and nothing else can (step 2):
   contradiction with step 1. Hence `O` moves only by sticky retraction pulls.
4. **Counting.** Pulses come from finished observer moves, at most one per move
   (`pulses_le_obsMoves`), so over `[0, T)`: `E <= 1 + #(O moves) = 1 + R_O`, with `E` the
   extensions and `R_O` the retractions that pull `O`. Retractions number at most `E + K`, and
   each pulls at most one block (PL1), so **retractions that pull a non-observer number at most
   `K + 1` over the whole run.**
5. **The rear non-observer only moves by pulls.** Let `m` be the least X of a non-observer
   block. A block at `x = m` moves `+X` only by a push from a `+X` piston at `m - 1` (a
   non-observer left of `m`: impossible) or by a sticky `-X` pull. Each block moves at most once
   per tick (moving blocks are immovable), so `m(t+1) <= m(t) + 1`, with equality only if some
   non-observer is pulled in tick `t`. So `m(T) <= m(0) + K + 1`. ∎

**What it means.** With observer power at PL1, a mover needs at least two observers (or other
sources); the self-sustaining clock in `README.md` uses two. Step 3 is the key fact: one
observer can never be pushed, only pulled, and each pull buys one extension, so pulls of other
blocks are never paid for. With two observers, `O1` can power a piston that pushes `O2`.

**Single redstone block or rod (rest of 1.11).** Step 3 holds for any single power block `R`:
`pistonPowered` never takes power from the cell in front of the piston (rods and redstone
blocks power every other neighbour; there are no solids, so no hard power), so in a token-free
run `R` is never pushed, only pulled. Step 2 fails (`R` powers up to 5 pistons at once), but
a powered piston cannot retract (state 2 waits for no power) and `R` powers nothing while it
moves, so every retraction of a piston that `R` powered needs a pull of `R` in between. One
pull of `R` can release several pistons, so the count is not one-for-one as with the observer,
and the general case is open. Lead for the 5-block case (P, Q, U, D, R): `R` moves `+X` only when `Q`
pulls it, so `Q` must pull `R` at least once per period; `Q` was powered by `R` at its extension
(so `R` was a non-front neighbour of `Q`), and must find `R` at `Q - 2X` when it retracts, while
its arm blocks `Q - X`. Going around the arm takes at least 3 pulls of `R` by `P`, `U` or `D`
during one extension of `Q`, and each of those is a retraction that needs its own piston
unpowered. This is settled in 1.16.

**The loophole (multi-chunk runs), closed for one observer.** If a mover `M` in one chunk
moves `S` (made angry by a pulse in the previous tick) and `S`'s chunk turn starts after `M`
finishes it, `S` can extend from its token alone, at a new position, and step 3 fails. But a
flyer must fly under every oracle, and one oracle makes the run token-free: **in every tick, run
the (at most one) powered piston last** (its chunk last, it last in its chunk; the oracle of tick
`t` may depend on `t`, so it can be built along the run). Invariant `I(t)`: after `clearAngry`
at tick `t`, every angry piston is powered. Step: only the powered piston `S` can gain anger in
tick `t` (anger is set only in a piston's own state-0 turn, and only if it is powered or
already angry). If `S` takes its turn and fails, nothing moves it afterwards (it is last), so at
`t + 1` it is nonmoving, and unpowered because a single observer never pulses at two
consecutive stages (`PulseTwo.lean`, `tick_pulses_obs`), so its anger is cleared. If `S` skips
its turn (it was moved earlier in the tick), it was not angry: anger at `t` would need power or
anger at `t - 1`, and `S` was not powered at `t - 1` (no consecutive pulses), so by `I(t-1)` it
was not angry. So `I(t+1)`. Under `I`, every extension is powered in its own tick (step 1), and
steps 2-5 go through. **So 1.15 holds for the every-order definition, with no chunk
assumption: no PL1 machine powered by a single observer flies under every order.** (Assumes no
angry piston at the start, true for built machines.) The oracle argument uses only two facts: at most one piston is
powered per tick, and no piston is powered at two consecutive stages (a moving piston is never
powered, so `I` also says that no angry piston is moving). Any machine with these two properties
has a token-free run under this oracle.

For several powered pistons per tick (redstone, rod, several observers) "run the powered
pistons last" can clash with the chunk grouping, so 1.16 needs another argument for multi-chunk
runs. Notes for 1.17: 1.16 needs only token-freeness (every extension powered in its own
tick), not calm tick starts; with a permanent source a powered piston that failed simply retries
while still powered. A token firing needs an angry piston that is moving at a power stage and
whose chunk turn starts after its mover finished it (a different chunk). Rule "every mover before
the pistons it moves" (achievable inside a chunk, a constraint on the chunk order across chunks)
stops fail-then-moved; what remains is an angry powered piston moved before its own turn, which
is then angry and moving at the next stage, and needs its chunk before its finisher's chunk there.
Whether all these chunk-order constraints can be met at once is the open point.

Lean route: a token-free hypothesis (`∀ t, extensions at t ⊆ pw(t)`), steps 2 and 3 per tick
from `pistonPowered`, then the counting with `restPw`, `pulses_le_obsMoves` and a rear-min lemma
like `chain_stuck`; then the oracle construction above discharges the hypothesis.

### 1.16 Five blocks never fly at PL1 (paper proof, token-free runs; 1.11 done in one chunk; generalised and in Lean as 1.19)

**Claim.** In a token-free run (e.g. one chunk), no PL1 machine of 5 blocks flies. By
`pl1_flyer_needs` and `pl1_needs_opposite` (Lean) the blocks are a `+X` piston `P`, a sticky
`-X` piston `Q`, two opposite sideways pistons `U`, `D`, and one power block `R`. If `R` is an
observer, 1.15 applies. Otherwise `R` is a redstone block or a rod; with no solids both power
exactly the pistons that have `R` as a nonmoving neighbour on a side other than their front.

1. **`R` is never pushed** (1.15, step 3): a pusher is powered in its own tick (token-free),
   only `R` powers, and `R` does not power from the pusher's front cell.
2. **X moves of `R`.** `U`, `D` move nothing in X. `+X` moves of `R` come only from `Q`'s pulls
   (`P` would have to push it). `-X` moves come only from `P`'s pulls (sticky `P`) or `Q`'s
   pushes.
3. **Each pull of `R` by `Q` costs two pulls of `R` by `P`.** Let `Q` extend at tick `t1` and
   retract, pulling `R`, at `t2`. At `t1`'s power stage `R` powers `Q`, so `R` is a non-front
   neighbour: `x_R >= x_Q`. At `t2`, `R` is at `Q - 2X`: `x_R = x_Q - 2`. `Q` cannot move
   in between (states 1-3 are immovable), so `R` makes at least two `-X` moves inside the window
   `[t1, t2)`; they are not `Q`'s pushes (`Q` is extended), so they are pulls by `P`. Windows of
   different `Q` cycles are disjoint.
4. So with `Q_R` and `P_R` the pulls of `R` by `Q` and by `P` over `[0, T)`:
   `P_R >= 2 (Q_R - 1)` (one window may start before 0), and
   `x_R(T) - x_R(0) <= Q_R - P_R <= 2 - Q_R <= 2`. **`R` never gets more than 2 cells ahead.**
5. **Everything stays near `R`.** A block moves `+X` only by a push from `P` (powered then, so
   `x_P <= x_R + 1` and the block lands at `<= x_R + 3`) or by a pull from `Q` (powered at its
   extension, so `x_Q <= x_R` then and still at the pull, and the block lands at `x_Q - 1`).
   So every block's X stays below `max(initial X, x_R(0) + 5)`: speed 0. ∎

**More than five blocks.** The proof never used that there are only five blocks, only that `R`
is the only power block (no solids, so a rod cannot hard-power anything) and that `Q` is the
only `-X` piston (so the windows of step 3 are disjoint and nothing else pulls `R` forward). Any
number of `+X` pistons (each powered push happens next to `R`, and only `+X` pistons pull `R`
back), sideways pistons and passive non-solid blocks are allowed. So: **in a token-free run, a
PL1 machine with a single redstone block or rod as its power and a single `-X` piston never
flies.**

**Two `-X` pistons.** Windows of different `-X` pistons can overlap, but each `-X` move of `R`
lies in at most one window of each `-X` piston. Over `[0, T)` with `k` pistons facing `-X`,
`Q_R` pulls of `R` by them and `M` moves of `R` in `-X` (all pulls by `+X` pistons, since `R` is
never pushed): each window holds at least 2 `-X` moves (plus one for every pull of `R` by another
`-X` piston inside it), so `k M >= 2 (Q_R - k)` and `x_R(T) - x_R(0) <= Q_R - M <=
Q_R (1 - 2/k) + 2`. For `k <= 2` this is bounded: **one redstone block or rod with at most two
`-X` pistons never flies (token-free).** From `k = 3` on, three windows can share each backward
move and the count allows `R` to advance; whether the geometry allows it is open.

**One observer plus solids (fan-out).** Step 3 of 1.15 survives: a piston `S` pushing `O` has `O`
at `S + d`, and a solid `B` powering `S` sits at `S + e` (`e != d`), so `B - O = e - d` has length
`sqrt 2` or `2` and `O` cannot face `B`. So in a token-free run the lone observer is still never
pushed. But one pulse now powers up to 5 pistons through `B`, so step 4's one-for-one count fails
(extensions <= 5 x pulses), and the oracle of 1.15 must order several powered pistons. Open.

With 1.15 this gives **the six-block lower bound (1.11) for token-free runs**: every PL1 flyer that
lives in one chunk needs at least 6 blocks, and with observer power it holds under every order
in any chunks (1.15's oracle). The Lean five-block bound (`pl1_five_blocks`) is movement only;
this one uses power. Open: a redstone block or rod as the source across a chunk border.
Lean route: the per-tick facts (powered in own tick, never pushed, the window argument for `Q`)
on top of the `PL1/OneObserver.lean` work.

### 1.18 Minimum power supply of a PL1 flyer (summary, 2026-12-02)

What a PL1 flyer cannot be powered by:

| power | status |
| --- | --- |
| one observer, nothing else (`ObsPowered`, at most one observer) | **impossible under every order (Lean: `pl1_one_obs_no_flight`)** |
| one observer, redstone block or rod, plus any pistons and solids (fan-out, glue) | impossible in token-free runs (paper 1.20; **Lean `pl1_one_emitter`** under calm tick starts) |
| one redstone block, or one rod with no solid, any pistons | impossible in token-free runs (paper 1.19; **Lean `pl1_one_source`** under calm tick starts) |
| two observers firing each other | possible as power (the `clock` gadget); no flyer yet |

So, in token-free runs, every PL1 flyer needs at least two power-emitting
blocks, and they must push each other forward (1.20, 1.21; across chunks see 1.17). The construction target stays the cross-firing observer pair (`clock`).

**Caveat on "one chunk" (2026-12-02).** Chunks are 16 x 16 columns (`Config.chunkOf`), so a
machine whose pistons stay in one chunk at every tick cannot fly anyway, and the one-chunk forms
(`pl1_one_source_1ch`, `pl1_one_obs_adv_1ch`, and "one chunk" in the rows above) say nothing about
real flyers. The content of these results is the *token-free* form: any run in which every
extension is powered in its own tick stays bounded. To turn that into "does not fly under every
order" one needs an oracle that keeps a crossing-the-borders run token-free (1.17). That is done
only for a single observer without solids (1.15, `pl1_one_obs_no_flight`). For a single
redstone block or rod, for an emitter with solids, and for the leapfrog rule, 1.17 is the open
step: the rows above are "impossible in token-free runs", not yet "impossible under every
order".

**Six blocks.** A 6-block PL1 flyer has `P`, `Q`, `U`, `D` (Lean needs-lemmas) and two more
blocks. If one of them is the only power block: an observer is excluded under every order (1.15
holds with any other blocks), a redstone block is excluded in token-free runs (1.16, any
passive blocks; a redstone block does not hard-power solids), and so is a rod with no solid. A
sixth piston with one power block: excluded the same way (1.19, any pistons). One power block
plus a solid (fan-out) is excluded in token-free runs by 1.20. Left open: two power blocks
(observer + observer, observer + redstone/rod, two of redstone/rod), which by 1.21 must push
each other forward. The bounded `pl1-movegame` search found no skeleton
of `P`, `Q`, `U`, `D` that carries a second power block in small boxes (HANDOFF), which points
to 7 blocks at least, but that is not a proof.

### 1.17c One hub: only chains pushed across a border can fire tokens (paper, 2026-12-02)

Setting: one emitter that is a redstone block, or an observer (with any solids), or a rod with
no solid in front of it. Then in a token-free tick all powered pistons are neighbours of one
**hub** cell `X` (the redstone block or rod itself, the solid the observer faces, or the single
piston the observer faces). Two neighbours of one cell are never adjacent, so **no powered
piston pushes another powered piston**.

Consequences for the order argument of 1.17a (with `tick_tokenFree_ordered`, `TokenOrder.lean`):
- *Fresh* dangerous pistons (a powered piston fails in its own turn and is moved later in the
  tick) are moved by a **pull**: a push would come from a powered piston (token-free tick),
  adjacent to a powered piston. A pull that crosses a chunk border lands the piston in its
  puller's chunk, so it gives no order constraint, and one that does not cross is consistent with
  the tick's order (1.17a lemma). So fresh dangerous pistons never force a new constraint.
- What is left is the *chain*: a piston that is already dangerous at the tick start, is
  finished by its mover, and is then **pushed** across a chunk border by a powered piston
  later in the same tick. Only that event can ask for an order (`C + u` before `C`) that the
  previous order does not give.
- A chain needs a dangerous piston, which needs an earlier fresh failure, so every token traces
  back to a failure of a powered piston followed by a run of moves, one per tick, the last one a
  push across a border.

So the every-order question for these emitters reduces to the chain case. Not covered: a rod
facing a solid (two hubs, the rod and the solid, whose neighbours can be adjacent).

### 1.17b One observer plus solids under every order: what an oracle has to handle (notes)

For `pl1_one_emitter` with a single observer `O` (any solids), the oracle of 1.15 has to cope
with up to 5 powered pistons per tick (the neighbours of the solid `T` that `O` faces). Facts
that help:
- **Powered ticks are isolated.** `O` never pulses at two consecutive stages (`PulseTwo.lean`),
  so after a tick with powered pistons comes a tick with none. In that tick no piston can fail
  (failing needs power or anger), so the oracle there is free to serve the order constraints of
  1.17a.
- **Powered pistons never move each other.** All of them are neighbours of the one cell `T` (or
  the single piston `O` faces), and two neighbours of one cell are never adjacent, so no powered
  piston has another one at its front; and powered pistons extend, they do not pull.
- So in a powered tick the only danger is an *unpowered* piston `M` (a retraction, or a frozen
  piston's later stage) in another chunk that moves a powered piston after it failed. Rule:
  run `M`'s chunk first when `M` would move a powered piston (then the powered piston is moving
  at its chunk turn and gets no turn at all). This fails only if two chunks each hold a mover of
  a powered piston in the other, which needs `T` within 2 cells of a chunk border.

Open: that corner case, then the Lean version (the `lastOracle` construction with several
powered pistons).

### 1.19 One permanent source is never enough, any number of pistons (**Lean: `pl1_one_source`**, `PL1/OneSource.lean`; calm tick starts)

The window count of 1.16 steps 3-4 is not needed. **Invariant** (with `B` the largest X at the
start): `x_R <= B`, every frozen (states 1-3) `-X` piston has `x <= B + 1`, and every block has
`x <= B + 3`.

- `R` moves `+X` only when a `-X` piston `Q` pulls it (`R` is never pushed, 1.16 step 1), and
  then lands at `x_Q - 1`.
- `Q` is frozen from its extension to its retraction and does not move. At its extension `R`
  powered it from a non-front side, so `x_Q <= x_R <= B`. So the pull puts `R` at `<= B - 1`.
- Any other block moves `+X` by a push from a powered `+X` piston (`x <= x_R + 1 <= B + 1`, block
  lands at `<= B + 3`) or by a `-X` pull (lands at `x_Q - 1 <= B`).

This holds for **any number of `-X` pistons**: overlapping windows do not matter, because each
pull is bounded by its own puller's position at its extension. So in a token-free run **a PL1
machine powered by one redstone block (or one rod with no solid) never flies, whatever else it
holds.** That closes the "three or more `-X` pistons" row of 1.18. (A first draft of this
section counted windows per axis and got a 10-block lower bound. The invariant makes that
moot.)

Lean: `pl1_one_source` (every block stays at `X <= B + 3`) and `pl1_one_source_adv` (bounded
advance), under calm tick starts (`NoAngry (tickStart _)`). With a permanent source a blocked
powered piston stays angry while powered, so calm starts fail for some honest machines. The
paper needs only "every angry piston at a tick start is powered", which holds in one chunk.
Lean now has the one-chunk form with no anger hypothesis (`AngryPw.lean`:
`tokenFree_of_oneChunk`, `pl1_one_source_1ch`). The hypothesis "every angry piston at a tick start
is powered" is false in general even in one chunk (`not_angryPw_of_moving`: a piston that fails
and is pushed later in the tick is angry and moving), so the one-chunk invariant tracks moving
angry pistons instead (`CalmInvM`). Across chunks (several powered pistons per
tick), whether some oracle keeps the run token-free is still 1.17.

### 1.20 One power-emitting block is never enough, solids included (**Lean: `pl1_one_emitter`**, `PL1/OneEmitter.lean`; calm tick starts; paper: token-free)

**Claim.** At PL1, in a token-free run, a machine with exactly one power-emitting block `R` (an
observer, a redstone block or a rod), and any number of pistons, solids (stone, glazed, slime,
honey: `isSolid` in `Sim.lean`) and other blocks, never flies: with `B` the largest X at the start, every block stays at
`X <= B + 4`. This closes the fan-out rows of 1.18 ("one observer plus solids", "rod plus a
solid") in token-free runs, and gives 1.15 and 1.19 again without counting pulses.

From `Sim.lean`: `pistonPowered` takes power from a neighbour `p + e` with `e != d` (never the
front), either a source there (rod, redstone block, or an observer facing `p`) or a solid there
that is `hardPowered`; `hardPowered t` needs a rod or pulsing observer at `t - d'` facing `d'`, so
the source is a neighbour of the solid.

1. **A powered piston is near `R`.** If `S` is powered, the powering cell `S + e` is `R` itself
   or a solid next to `R`. So `|x_S - x_R| <= 2`, and more precisely, for a piston facing `-X`
   (`e` is `+X` or sideways), `x_S <= x_R + 1`; for a piston facing `+X`, `x_S <= x_R + 2`.
2. **`R` is never pushed** (as 1.15 step 3). A pusher `S` facing `d` has `R` at `S + d` (also at
   the power stage: a block moved earlier in the tick is immovable). Direct power from `R` would
   need `R` at `S + e`, `e != d`. Power through a solid at `S + e` needs `R` next to that solid, at
   `S + e - d'`; then `R - (S + e) = d - e`, which has length `sqrt 2` or `2`, not 1. And the run is
   token-free, so `S` was powered.
3. **Invariant `x_R <= B`.** `R` moves `+X` only by a pull from a `-X` piston `Q`, landing at
   `x_Q - 1`. `Q` is frozen from its extension to the pull and does not move; at its extension it
   was powered, so `x_Q <= x_R + 1 <= B + 1` (step 1). So `R` lands at `<= B`.
4. **Everything else.** A `+X` push comes from a powered `+X` piston (`x <= B + 2`), landing at
   `<= B + 4`. A `+X` pull comes from a frozen `-X` piston (`x <= B + 1`), landing at `<= B`. ∎

Glue does not matter: at PL1 a discovered move holds only its first cell (`closure` fails as
soon as the set has more than one block), so a push moves exactly the block in front and a pull
exactly the block two ahead, slime or not.

So **along token-free runs, every PL1 flyer needs at least two power-emitting blocks.** For one observer and no solid this holds under every order (Lean, 1.15). For the
other cases the multi-chunk question is 1.17.

### 1.21 Two or more sources: the leading source must be pushed (**Lean: `pl1_leapfrog`**, `PL1/LeapFrog.lean`; calm tick starts)

With several power-emitting blocks, steps 1, 3 and 4 of 1.20 still bound pulls: a
`-X` piston powered at its extension by source `R_j` sits at `x <= x_{R_j} + 1`, so whatever it
pulls (a source included) lands at `<= x_{R_j}` at that time. Let `M(t)` be the largest X ever
reached by a source up to tick `t`. **`M` rises only when a source is pushed `+X`**, by a piston
powered by *another* source (step 2: a source never powers its own pusher). For flight `M` must
rise without bound, so **the sources must push each other forward, leapfrog style, forever.** A
pushed source lands at `<= x_{R_j} + 4`, so each push gains at most 4 cells over the pusher's source.
Design rule for the construction (3.x): in a two-observer flyer, the front observer is always
moved forward by a push that the rear observer fires, and the rear one catches up by its own
push or a pull. The `clock` gadget (each observer fires the other's shuttle) has that shape.

### 1.17a Tokens across chunks need a chunk-border crossing (paper; core in **Lean: `tick_tokenFree_ordered`**, `PL1/TokenOrder.lean`)

Toward 1.17 (making 1.19 / 1.20 hold under every order). Facts from `Sim.lean` (THEORY 1.15
step 1): anger is set only in a piston's own state-0 turn; `clearAngry` removes it from every
nonmoving unpowered piston; a moving piston is never powered and is not among its chunk's
`candidates` (read when the chunk turn starts); a moved block is finished only in its mover's
turn of the next tick, and a mover in states 1-3 does not move. Call an angry piston that is
moving at a tick start **dangerous**, and its mover its **finisher**. A *token firing* at tick
`t + 1` is a dangerous `S` whose chunk turn starts after its finisher `M` has finished it, so
`chunk(S) != chunk(M)` and `chunk(M)` runs first. Every other extension is powered in its own
tick (an angry nonmoving piston at a tick start is powered, or its anger was cleared).

**Lemma (order consistency).** If `S` is dangerous at the start of `t + 1` with finisher `M`, then
in tick `t`, `S`'s chunk (its chunk during tick `t`) ran no later than `M`'s chunk.
- *Fresh:* `S` failed in its own turn at `t`, then `M` moved it. `M`'s turn came after `S`'s
  turn, and chunks run contiguously.
- *Chain:* `S` was already dangerous at `t` with finisher `F`, and with no token firing at `t`
  its chunk ran before `F` finished it (or `S` shared `F`'s chunk). `M` moved `S` after `F`'s
  turn, so `M`'s chunk is not before `S`'s.

**Corollary.** Under an oracle that keeps one fixed chunk order every tick, **a token can fire
only for an angry piston that crossed a chunk border in the previous tick**. Otherwise its chunk
at `t + 1` is its chunk at `t`, which runs before its finisher's chunk again, so its chunk turn
reads it as moving and it gets no turn; after that it is finished, and its anger is cleared at
the next tick start unless it is powered there. (Within one chunk this is 1.15 step 1.)

**Which crossings matter.** Chunks are 16-wide columns, so a mover and the cell next to it
never straddle two borders. If `S` crosses a border by a *pull*, the puller sits next to `S`'s
new cell on the far side, in `S`'s new chunk: no constraint. If `S` crosses by a *push* in
direction `u`, the pusher sits behind `S`'s old cell, in `S`'s old chunk `C`, and the constraint
is `C + u` before `C`. Vertical moves never change the chunk. So with the fixed order "larger
chunk X first, then larger chunk Z first", **a token can fire only for an angry piston that was
pushed across a chunk border in `-X` or `-Z` in the previous tick** (and the mirrored orders
move the bad directions to `+X` or `+Z`).

**What is left.** A crossing `S` pushed from chunk `C` into chunk `C'` by a pusher in `C` needs
`C'` before `C` at the next tick. Pulls by a `-X` piston land next to the puller, so a pull
across a border puts `S` in the puller's chunk (no constraint) unless the puller is itself near
a corner. The open case is two such constraints in opposite directions in the same tick, for
example `S1` pushed from `C` to `C'` while another dangerous `S2` in `C` waits for a finisher in
`C'`: the next tick then needs both `C' < C` and `C < C'`. A proof of 1.19 / 1.20 under every
order must either choose the order at tick `t` to avoid such pairs, or bound what one token can
do. A token fires a piston that has moved once per tick since it was last powered (anger
survives only while it keeps being moved, one move per tick). If that number of moves can be
bounded (say by 1), the bounds of 1.20 survive with that much slack.

### 1.22 Pushes never let an emitter overtake (**Lean: `push_src_behind`, `follower_not_pushed`, `tick_leapfrog_leader`**, `PL1/Overtake.lean`; paper: token-free)

**Lemma.** Let a `+X` piston `S` push an emitter `E_i` (at `S + X`), powered by an emitter `E_j`
(`j != i`, 1.20 step 2). Directly (`E_j` at `S + e`, `e != +X`, so `x_{E_j} <= x_S`):
`x_{E_i} = x_S + 1 >= x_{E_j} + 1` before the push. Through a solid `T` at `S + e` (so
`x_T <= x_S`, and `E_j` next to `T`, `x_{E_j} <= x_S + 1`): `x_{E_i} >= x_{E_j}`. **So the pushed
emitter is already strictly ahead of the one that fired the push (level at best, through a
solid).** A `+X` push only widens an existing lead.

**Two emitters, no solids.** Call the one with larger X the leader `L`, the other the follower
`F`.
- `F` is never pushed `+X`: the push would be fired by `L` (a source never fires its own pusher),
  and then `F` would already lead `L`.
- So `F` advances only by pulls. A `-X` puller `Q` powered at its extension by `L` has
  `x_Q <= x_L`, and lands `F` at `x_Q - 1 <= x_L - 1` (with `x_L` taken at `Q`'s extension).
  Powered by `F` itself, it lands `F` behind `F`'s own earlier X: no gain.
- `L` advances by pushes fired by `F`, and only when `F` is 1 or 2 cells behind (`x_S` is
  `x_F` or `x_F + 1`, and `L` at `x_S + 1`). After the push `L` leads by 2 or 3.
- The lead changes hands only if `L` moves back (a `-X` move) below the X it had when it powered
  the puller that brought `F` forward.

**Shape of a two-emitter flyer.** The leader is pushed (fired by the follower, from 1 or 2
cells behind), the follower is pulled back up behind the leader (by a `-X` piston the leader
powered), and this repeats. Every period has at least one leader push and one follower pull.
This is a constraint for the construction, not an obstruction. In the `clock`, `SA` pushes `WA`
from `x = 1` to `x = 2`, fired by `WB` at `x = 0`: the pushed observer is ahead, as the lemma
demands. What the clock lacks is net `+X` drift and a way to carry its pistons.

**With observers, the loop times itself.** `F` is pulled, so it pulses at the next stage and can
fire `S`; `S` pushes `L`, which pulses and can fire the next `-X` puller `Q`; `Q` retracts once
`L`'s pulse is over (a powered piston cannot retract, and an observer pulse lasts one stage),
pulling `F` up again. Each step is one observer move, so it supplies the next step's pulse.
The geometry has to close: `F` must arrive at a side of `S` facing it, and `L` must land at a
non-front side of `Q` facing it. With only `S`, `Q`, `L`, `F` it does not close (for example
`S` at the origin facing `+X`, `F` at `S + Y`: then `Q = F + X = (1,1,0)` and `L` lands at
`(2,0,0)`, not next to `Q`), so the loop needs relay pistons or sideways moves.
