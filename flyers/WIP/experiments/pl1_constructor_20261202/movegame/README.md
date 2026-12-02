# PL1 move game (2026-12-02)

The PL1 move law, proved in Lean for any facings (`formal/Formal/PL1/Move.lean`, `turn_step1`):
one piston turn moves at most one block one cell, pushed by the extending piston just behind it
or pulled by the retracting sticky piston two cells ahead. The *move game* keeps only that law
and relaxes power, timing and arms: moves are instantaneous and any piston may act at any time.
Two variants:

* **relaxed** (default): a sticky piston may push and leave the block (a "drop"). The real sim
  allows this when the pushed block is immovable or gone at the retraction, e.g. it is a piston
  that is already extending (`../README.md`, gadget `install_sticky_held`).
* **strict** (`--strict`): a sticky piston only pulls and a plain piston only pushes (a short
  pulse on a sticky piston with a block in front pushes it and pulls it straight back).

`movegame.py KINDS W H [--strict]` enumerates every placement of the given blocks in an X span
`W` and lanes `Y in [0, H)` (one Z layer), and decides exactly whether some cycle of moves
returns to the same shape shifted +1 in X (strongly connected components plus a potential
check, then a shortest witness). `mindrops.py KINDS W H` finds the cycle with the fewest drops.
Kinds: `P` +X piston, `Q` sticky -X, `U`/`D` sticky +Y/-Y, `u`/`d` plain +Y/-Y, `O` anything
else (a power source). Each run takes seconds to a few minutes.

## Results

| blocks | box (W x H) | variant | advancing cycle? |
| --- | --- | --- | --- |
| `PQ` | 3 x 1 | any | yes (the inchworm) |
| `PQO` | 4 x 1 | relaxed | no (the X-only theorem) |
| `PQOU`, `PQOD`, `PQOUU` | 4 x 4 | relaxed | no (opposite sideways pistons are needed, as `pl1_needs_opposite` says) |
| `PQOUD` | 3 x 4 | relaxed | no |
| **`PQOUD`** | **4 x 4** | **relaxed** | **yes: 13 moves per +1, at least 4 drops** |
| `PQOUd`, `PQOuD`, `PQOud` | 4 x 4 | relaxed | no |
| `PQOUD`, `PQOUd`, `PQOuD`, `PQOud`, `PQOUu`, `PQODd` | 4 x 4 | strict | no |
| `PQOUD`, `PQOUd`, `PQOud` | 5 x 4, 4 x 5 | strict | no |
| `PQOUDu`, `PQOUDd`, `PQOUud`, `PQODud`, `PQOUUD`, `PQODDU`, `PQQOUD`, `PPQOUD`, `PQOUDO` | 4 x 3 | strict | no |
| `PQOUDu`, `PQOUDd`, `PQOUud` | 4 x 3 | relaxed | no (box too small) |
| `PQOUDO` (two power blocks) | 4 x 4 | relaxed | no |

The 5-block witness (`python movegame.py PQOUD 4 4` prints it one lane lower), absolute coordinates `(x, y)`:
start `D(0,3) O(3,3) P(0,1) Q(2,2) U(1,1)`;

1. P pushes U (1,1)->(2,1)
2. D pulls P (0,1)->(0,2)
3. Q pulls P (0,2)->(1,2)
4. U pushes Q (2,2)->(2,3) *(drop)*
5. Q pulls D (0,3)->(1,3)
6. U pulls Q (2,3)->(2,2)
7. P pushes Q (2,2)->(3,2)
8. Q pulls P (1,2)->(2,2)
9. U pushes P (2,2)->(2,3) *(drop)*
10. P pushes O (3,3)->(4,3)
11. U pulls P (2,3)->(2,2)
12. Q pushes P (2,2)->(1,2) *(drop)*
13. D pushes P (1,2)->(1,1) *(drop)*

end `D(1,3) O(4,3) P(1,1) Q(3,2) U(2,1)` = start + (1, 0). Each drop is followed at once by a
move that makes the pushed block immovable or takes it away (it fires, or another piston moves
it), which is exactly the real-sim hold trick.

## What it means

* The Lean necessary conditions for a PL1 flyer (a `+X` piston, a sticky `-X` piston, a power
  source, two opposite sideways pistons) are **tight for movement**: those five blocks suffice.
  So the remaining PL1 case cannot be closed by row/closure (movement) arguments; a proof of
  impossibility must use power and timing.
* Without drops nothing flies in the boxes tried. Conjecture: **every PL1 flyer needs drops**
  (a sticky piston whose retraction fails to pull back the block it pushed). If true this is a
  movement-level theorem worth proving in Lean.
* **Real sim:** the skeleton runs with power injected from outside (17 pulses per period: 13
  fires and 4 holds for the drops; 44 ticks; 20/20 seeds and phases, 3 periods;
  [skeleton/README.md](../skeleton/README.md)). `formal/Formal/PL1/Five.lean` proves fewer
  than five blocks never fly, so five is exactly the movement minimum.
* Not yet done: power. One observer moving once per period cannot fire 13 piston cycles, so a
  real flyer needs a power layer (more observers, or redstone blocks whose adjacency changes as
  the skeleton moves), which needs more blocks and more moves.

## Why drops matter (five blocks: in Lean, `strict_no_advance` in `formal/Formal/PL1/MoveStrict.lean`, any box)

Take the strict game with sticky sideways pistons only (`U`, `D` and the Z analogues), so every
sideways move is a pull. A sticky `+Y` piston at lane `y` moves blocks only from lane `y+2` to
lane `y+1`, which is `-Y`. A sticky `-Y` piston at lane `y` moves blocks only from `y-2` to
`y-1`, which is `+Y`. X moves never change lanes, and a piston's facing never changes, so each
sideways piston moves blocks between two fixed lanes (relative to itself), always the same
way. In particular:

* `U` can only be moved sideways by a `D` and vice versa. In a periodic flyer each block's
  net lane change per period is 0, so with one `U` and one `D` neither ever changes lane.
* So `U`'s lane `y_U` is fixed. Its blocks change only through `D`'s moves `y_D-2 -> y_D-1`.
  If `y_D = y_U+1` the lane only ever gains blocks; if `y_D = y_U+2` it only ever loses them;
  otherwise it never changes. Either way its membership changes finitely often. After that it
  is a lane with fixed membership that holds `U`, a block that is neither a `+X` piston nor a
  sticky `-X` piston, so `chain_stuck` (the argument of `pl1_outside_closure`) gives a block
  that never advances again: speed 0. (Blocks may oscillate between the lanes *between* `U`
  and `D`, for example when `y_D = y_U+3`, but that does not help `U` itself.)

In the 5-block witness, `D` pulls `P` up (1->2), and only the drops (`U` pushes `P` 2->3, `D`
pushes `P` 2->1) let `P` leave the middle lane again. The general strict statement (plain
sideways pistons too, several of each facing) is still open. The searches above found nothing
up to 6 blocks.

## Rust runs (`pl1-movegame`, larger boxes, 3D)

`target/release/pl1-movegame KINDS W H [D] [--strict] [--mindrops] [--starts N]` (source
`tools/src/bin/pl1-movegame.rs`; build with `cargo build --release --manifest-path
tools/Cargo.toml --target-dir target --bin pl1-movegame`) is the same exact game in Rust, with
3D boxes (Z in `[0, D)`), Z pistons `N`/`S` (sticky +Z/-Z) and `n`/`s` (plain), plain `-X` `q`,
and repeated `O` blocks. It reproduces every Python count above (e.g. `PQOUD 4 4`: 429120
states, 311808 edges, fewest drops 4 in 13 moves; strict: none) and handles ~55M states in about
20 s. Outputs: `rust_runs/`. `--mindrops` tries at most `--starts` start states per component
(enough for every run here: each advancing component has <= 3).

| blocks | box (W x H x D) | variant | advancing cycle? |
| --- | --- | --- | --- |
| `PQOUD` | 4 x 4 x 2 | relaxed | yes, 13 moves / 4 drops (8 components: the 2D witness in either layer, nothing new in 3D) |
| `PQONS` | 4 x 1 x 4 | relaxed | yes, 13 moves / 4 drops (the witness turned into the X-Z plane) |
| `PQOUDO` (two power blocks) | 5 x 4, 4 x 5, 5 x 5, 6 x 4 (34.5M states, 9 s), 4 x 3 x 2 | relaxed | no |
| `PQOUDOO` (three power blocks) | 4 x 4, 5 x 4 (55.5M states) | relaxed | no |
| `PQOUDOu`, `PQOUDOd`, `PQOUUDO`, `PQODDUO`, `PPQOUDO`, `PQQOUDO` | 4 x 4 | relaxed | no |
| `PQOUDu`, `PQOUDd`, `PQOUud`, `PPQOUD`, `PQQOUD` | 4 x 4, 5 x 4 | strict | no |
| `PQOUD` | 4 x 4 x 2 | strict | no |
| `PQONS` | 4 x 2 x 3, 4 x 3 x 3 | strict | no |

Reading: the only movement skeleton found with a power block is the 5-block one, and it
carries exactly one non-piston block. **No box tried lets a second non-piston block ride
along**, even with a sixth or seventh piston (4 x 4) or more room (5 x 5, 4 x 3 x 2). A powered
flyer needs more than one power block (one observer pulsing once per period cannot fire 13
cycles), so the power layer needs larger skeletons than these boxes, or more pistons in a
bigger box. Strict (no-drop) machines stay negative in every box, including 3D and Z pistons.

## Power: what the counts allow (2026-12-02)

An extension needs a powered stage, but a retraction needs none: it happens when power is
gone. With observers as the only power and no fan-out, extensions <= pulses
(`card_powered_le_pulses`) and pulses <= observer moves (`turn_new_pulse`). A sticky piston
that pushes an observer and pulls it back uses one pulse and makes two. So the counts do not
forbid a self-powered PL1 flyer. It needs observer shuttles (or fan-out through a solid block),
and those observers must also be carried. Since no small box carries a second power block with
one `P`, `Q`, `U`, `D`, the next design step is a larger skeleton: two skeletons that serve each
other, or a skeleton with shuttle units. Check it here first, then in the real sim with
`../skeleton/drive.py`-style injected power before closing the loop.
