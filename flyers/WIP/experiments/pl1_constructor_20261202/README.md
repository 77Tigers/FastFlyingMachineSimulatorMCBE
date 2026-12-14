# PL1 constructor primitives (2026-12-02)

Hand-built gadgets (no search) testing, in the real Rust simulator at push limit 1, the
primitives a Java-style universal constructor (mjtb49's PL1 flying machine) needs.
`build.py` writes each gadget for RNG seeds 0, 1, 2, 5, 42 x X/Z phases 0, 7, 8, 15
(20 runs each) into `gadgets/`; `check.py [TICKS]` traces them with
`target/release/fastflyer-research trace` and groups runs by their action sequence
(full output for 12 ticks: `check_out.txt`). Run both from the repository root, after
`cargo build --release --manifest-path tools/Cargo.toml --target-dir target --bin fastflyer-research`.

| gadget | what it shows | result (20 runs) |
| --- | --- | --- |
| `relay` | piston pushes observer, observer pulses into the next piston's back, ... (3 stages) | identical in all runs; one stage per 2 ticks (extends at 0, 2, 4) |
| `install_fire` | plain piston A installs cargo piston C; piston B delivers an observer behind C in the same tick | identical; C fires at tick 2 |
| `install_fire_late` | observer pulse pending while C is still moving | identical; C never fires (a moving piston gets no power, the pulse is consumed) |
| `fetch` | sticky extends into air; retraction pulls the stone two ahead to directly in front | identical |
| `fetch_piston` | same with a resting cargo piston ("remove") | identical |
| `pull_pulse` | a pulled observer pulses at its new cell and fires a piston | identical; fires at tick 4 |
| `drop_glazed` / `drop_stone` | sticky pushes glazed terracotta: pull fails, it stays; stone is pulled back | identical |
| `install_sticky_race` | sticky installer A retracts at tick 2 while C wants to fire at tick 2 | **order-dependent**: 9/20 pull C back unfired, 11/20 C fires and A's pull fails |
| `install_sticky_held` | as above, but a second pulse (stage 2) holds A one tick longer | identical; A retracts at tick 3 while C extends, pull fails, C stays |

Timing rules confirmed: an observer moved in tick t pulses at power stage t+2 (its move
finishes in t+1); a piston moved in tick t can first be powered at stage t+2; one relay
stage costs 2 ticks.

Conclusion: every constructor primitive (relay, install, fire, fetch/remove, drop) exists at
PL1 and runs identically under all 20 seed/phase combinations, with one caveat: "sticky
install then fire" races unless the installer is held powered one extra tick (or a plain
piston installs). Java block dropping has a deterministic analogue here: the pull of an
immovable (firing) piston or of glazed terracotta fails and the block stays.

## Power accounting for the skeleton (2026-12-02; stage step in Lean: `formal/Formal/PowerCount.lean`)

What the 5-block skeleton (`movegame/`, `skeleton/`) still needs is power. Its period needs
13 extensions plus 4 holds (17 powered stages), but its one observer moves once per period.
The counting rules that a power layer must satisfy, read off `SIMULATION.md`:

* An extension at stage t needs power at stage t. The only exception is an angry piston that is
  being moved during the clearing pass, which keeps `angry` and can then act without power.
* With observers as the only power and no solid blocks (stone, slime, honey, glazed) next to
  pistons, each observer move gives one pulse, and that pulse powers at most one piston (the
  one it faces) for one stage. So extensions + holds <= observer moves.
* At PL1 each extension moves at most one block, and so does each retraction, so
  observer moves + other moves <= 2 x extensions.
* So a sticky piston that shuttles an observer (push it, then pull it back) is a pulse
  amplifier: one extension gives two pulses. Fan-out goes further: an observer facing a solid
  block hard-powers it, and the block powers up to 4 more pistons at once.
* Redstone blocks and rods power pistons by adjacency. A piston they power stays extended
  until the adjacency breaks, and an extended piston cannot be moved, so the source itself
  must move away. That costs a move of the source for every release.

So a self-powered design needs observers that are moved often (shuttles), and those observers
must also get their +1 per period from the X movers. The next step is to search the relaxed
move game with extra observers and these counts as a filter.

## Logic and clock gadgets (2026-12-02)

Same method (`build.py`, 5 seeds x 4 phases at PL1). `check.py TICKS [NAMES...]` now limits
the run to the named gadgets and also records failed extensions (`extend failed`).
`check_out.txt` holds 12 ticks of every gadget; `check_clock_200.txt` holds 200 ticks of `clock`.

| gadget | what it shows | result (20 runs) |
| --- | --- | --- |
| `inhibit` | S pushes observer W one cell; W, now facing OUT's back, fires OUT | identical; S extends at 0, OUT at 2 |
| `inhibit_blocked` | a stone in W's destination: S's push would move 2 blocks | identical; S fails once at tick 0 (push limit exceeded, S becomes angry), never retries (the pulse is gone, so `angry` is cleared), no output. **AND-NOT gate works.** |
| `inhibit_blocked_held` | as above, with S powered by a redstone block | identical; S retries (fails) every tick while powered |
| `fanout` | observer pulse hard-powers a stone; 4 pistons (+-Y, +-Z) have their backs to it | identical; all 4 extend at tick 0, retract at 2 |
| `clock` | two sticky shuttles: SA shuttles observer WA along X, and WA's pulse at home fires SB; SB shuttles WB, and WB's pulse at home fires SA from the side; started by one pending pulse | identical over 200 ticks: SA extends at 0, 8, 16, ..., 192; SB at 4, 12, ..., 196; **period 8, runs forever** (25 cycles each, no failures) |
| `leaploop` | THEORY 1.22 power loop: `F` fires `P`, `P` pushes observer `L` to face stone `T`, `T` powers sticky `Q` from behind, `Q` pushes `F` and pulls it back (CONSTRUCTION.md) | 20/20 identical: `P` ext 0, `Q` ext 2, `Q` ret 4 (pulls `F`), `P` ext 6 with nothing in front: the loop runs once and stalls, as predicted (the skeleton must move `P`, `Q`, `T`, `F`) |

With these, PL1 in this simulator has wires (relay), fan-out, AND-NOT (inhibit), OR (two
observers facing one piston) and a clock built from one starting pulse. That is the logic a
finite controller needs. Each shuttle firing makes two pulses, and the clock uses only one of
them, so there is a spare pulse per firing to drive other pistons.
