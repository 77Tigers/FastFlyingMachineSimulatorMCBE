# PL1 flyer research: handoff (2026-12-02)

You are continuing research on push limit 1 (PL1) flyers for this repo's simulator
(`SIMULATION.md`, Lean model `formal/`). User definitions: a flyer must fly under every
update order, but one flying under even one specific order would already be a huge result.
User rules: Lean is the goal, and smart ideas and new theory are wanted, not blind brute
force. Never stop at "we need new theory": build it. Check in often, and use subagents for
parallel work.

## State

* **Java exists:** a Java Edition PL1 flyer exists
  ([mjtb49/Push-Limit-One-Flying-Machines](https://github.com/mjtb49/Push-Limit-One-Flying-Machines)).
  It is a universal constructor: a register machine plus a recursive arm that installs, fires
  and removes pistons, moving every block one at a time.
* **Primitives (`README.md`, `build.py`, `check.py`):** everything that constructor needs works
  here at PL1, with the same run under 20 seed/phase combinations: relay, install+fire, fetch,
  drop (the hold trick), AND-NOT by obstruction, fan-out, and a self-sustaining shuttle clock.
* **Lean (all build, no `sorry`, standard axioms):**
  * `formal/Formal/PL1/Move.lean`: the move law for any facings (`turn_step1`,
    `stateAt_steps1`).
  * `PL1/Five.lean`: `pl1_five_blocks`, fewer than 5 blocks never fly.
  * `formal/Formal/PowerCount.lean`: one powered piston per pulse; pulses come only from
    finished moves; the power stage clears every pulse; a per-turn potential (pending pulses +
    unfinished moves).
* **Power and speed (Lean, 2026-12-02 session):** one extension per powered piston or angry
  token (`restPw`); kinds never change (`KindPreserve.lean`); an observer never pulses at two
  consecutive stages (`PulseTwo.lean`). Speed bounds at PL1: 2 bps in general (`pl1_bound`),
  **1.9 without rods and redstone blocks** (`SpeedFan.lean`), **1.5 when powered by observers
  only** (`SpeedObs.lean`, no rod/redstone/solid). And now **1 bps observer-only** in Lean
  (`pl1_obs_one`, `SpeedObsPL1.lean`; THEORY 1.14). So a
  fast PL1 flyer must get power from solids (fan-out) or permanent sources. At any push limit
  the same ledger gives `5(2PL-1)(N-K)/(N+K)` (`speed_bound_obsW`); with the forward bound:
  observer-powered PL2 <= 2.61, PL3 <= 3.6 (`SpeedObsPL2.lean`).
* **Period budget (THEORY 1.14, paper):** an observer-powered PL1 flyer needs at least `2N - O`
  extensions and as many observer moves per period, period >= `2(2N - O)/O` ticks. The 5-block
  observer case: >= 9 extensions, 9 moves of the single observer, >= 18 ticks. This is the
  handle for 1.11 (observer case).
* **One observer is not enough (THEORY 1.15, paper proof, token-free runs, e.g. one chunk):**
  an observer directly in front of a piston cannot power it, so with a single observer as the
  only power, no extension ever pushes the observer; it is only pulled, each pull pays for one
  extension, so retractions pulling non-observers number at most `K + 1` over the whole run and
  the rear non-observer never advances. The multi-chunk token loophole is closed for one
  observer by the oracle that runs the powered piston last in every tick, so **no machine powered
  by a single observer flies under every order** (any chunks). **Now in Lean:**
  `pl1_one_obs_no_flight` (`PL1/OneObserver.lean`, `PL1/TokenOracle.lean`): a Wf observer-powered
  PL1 state with at most one observer and no stray anger has an oracle (powered piston last)
  along which it advances at most a constant.
* **Five blocks never fly (THEORY 1.16, paper, token-free runs):** with a redstone block or rod
  `R` as the source, `R` is never pushed and moves `+X` only by `Q`'s pulls; each such pull needs
  two `-X` pulls by `P` inside `Q`'s extension window, so `R` never gets more than 2 cells ahead,
  and every block stays near `R`. With 1.15: **no 5-block PL1 flyer in one chunk** (1.11 on
  paper). The proof works for any machine with one redstone block or rod and a single
  `-X` piston (any number of `+X` and sideways pistons), and with two `-X` pistons too (each
  backward move of `R` lies in at most one window per `-X` piston). Table of excluded power
  supplies: THEORY 1.18. Lean for 1.16: `pl1_one_source` (`PL1/OneSource.lean`, any number of pistons, calm tick starts; an invariant replaces the window count, THEORY 1.19). Paper 1.20: one emitter (observer, rod or redstone) plus any solids never flies in token-free runs; 1.21: with several emitters the leading one advances only by a push that another emitter fired (leapfrog). So a PL1 flyer (one chunk) needs >= 2 emitters that push each other forward. Open: redstone/rod across a chunk border (several powered pistons per tick, so
  "run the powered pistons last" can clash with the chunk grouping); Lean.
* **Strict game (THEORY 1.10):** with P, Q, U, D, O the no-drop game never advances, in any box,
  with sticky or plain sideways pistons (Lean: `strict_no_advance`, `PL1/MoveStrict.lean`;
  `strict_no_advance2`, `PL1/MoveStrict2.lean`). Drops need holds under every order (1.13).
* **Movement (`movegame/`):** in the relaxed move game, 5 blocks fly (P, Q, sticky +Y, sticky -Y,
  observer; 13 moves, at least 4 drops). That is the Lean minimum, so movement arguments cannot
  close PL1. Without drops nothing flies; there is a proof sketch for sticky-only sideways
  pistons in `movegame/README.md`.
* **Real-sim skeleton (`skeleton/drive.py`):** the 5-block skeleton runs in the real simulator
  with 17 injected pulses per period (44 ticks), 20/20 seeds and phases.
* **First carried pulse (`skeleton/TWO_COPY.md`):** two stacked copies, B 2 ticks later and 2 cells
  ahead in X. A's observer fires B's P, so 33 instead of 34 pulses are injected per period (20/20).
  The reverse direction is impossible for this pair: the tick arithmetic does not line up.
* **Gap:** power. The skeleton carries one observer, which pulses once per period. The exact
  Rust solver `target/release/pl1-movegame` finds no skeleton with one each of P, Q, U, D
  that carries a second power block (boxes up to 6x4, 5x5, 4x3x2; also with a 6th or 7th piston
  in 4x4).

## Next steps (in order)

The full work list is [CHECKLIST.md](CHECKLIST.md) (facts to pin down, theory, Lean,
construction). The items below are its short version.

1. **Bigger skeletons that carry several observers.** Two skeletons that serve each other (one's
   P/Q services the other's observer), or a skeleton plus a shuttle unit (a sticky piston and an
   observer, the clock gadget). Design them by hand from the 5-block witness. Use
   `pl1-movegame` only to check a pinned layout, or in boxes of 6x4 or less.
2. **Power-consistent schedule:** every extension must have a pulse that reaches its piston (one
   per pulse, or 4 through a hard-powered stone), and retractions need no power. Shuttles turn 1
   pulse into 2. Check it in the real sim with `skeleton/drive.py`-style injection first, then
   replace the injections one by one with carried observers.
3. **Lean:**
   * Done this session: pulses per run (`PowerTick`, `PulseTwo`), kind preservation, the exact
     X ledger by kind (`XLedger`), the strict 5-block game (`MoveStrict`), the diamond lemma
     (`Diamond`), speed bounds (`SpeedObs`, `SpeedFan`, `SpeedObsPL1`: observer-only PL1 <= 1).
   * Also done: `strict_no_advance2` (plain sideways), `tick_cost_pl` + `speed_bound_obsW`
     (any push limit), `DiamondInv.lean` (`tick_eq_of_inv`: order independence from pairwise
     commutation on an invariant, no path recursion).
   * Next: drops necessary in the general strict game (THEORY 1.10: needs a lane with fixed
     members holding a non-P/Q block); the six-block bound (1.11: start from the period budget,
     the single observer moved 9 times per period with every pulse landing on a ready piston);
     a footprint (frame) lemma: piston turns with disjoint cells commute, which makes the
     `tick_eq_of_inv` check local.
   * Once a flyer exists, verify it under every order (`Diamond.lean`, then `Verify.lean`).
4. **If a power obstruction shows up**, turn it into the impossibility theorem. It must use
   power or timing; movement alone is not enough.
5. **Power obstructions found (2026-12-02, second half).** One power-emitting block (observer,
   rod or redstone block) never suffices, with any pistons and any solids (Lean
   `pl1_one_emitter`, calm tick starts; THEORY 1.20). With several emitters the leading one
   advances only by a push that another emitter fired (THEORY 1.21, Lean `pl1_leapfrog`;
   THEORY 1.22: a push never lets an emitter overtake, so with two emitters the leader is pushed
   and the follower pulled). So any construction is built around a leapfrogging emitter pair: write
   down, per period, which emitter is pushed by which piston fired by which other emitter
   before anything else. Caveat: "one chunk" is no real case for a flyer (16-wide chunks; a flyer leaves every chunk), so
   these are token-free results; only the lone observer without solids is proved under every
   order. Open theory: (a) every order across chunks, the step that matters (THEORY 1.17a: under a
   fixed chunk order a token needs a chunk-border crossing); (b) whether two emitters can
   leapfrog at all while carrying `P`, `Q`, `U`, `D` (the six-block case is a movement question:
   `pl1-movegame` finds no 6-block skeleton in small boxes).
