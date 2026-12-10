# Extension bank

A lookup bank of **extension contracts**: small, reference-derived interfaces in
which some body movements are *prescribed* (injected +X strokes with hard load
caps) and the remaining hardware must deliver the declared output movement words.
These are **interfaces, not flyers**: nothing here is self-running, and nothing
here belongs in `flyers/bank/`.

Families: N2 = 8 ticks/+2 (2.5 bps), N3 = 10/+3 (3 bps), N4 = 12/+4 (3.333 bps).
One slot = 2 ticks; `m` = +1 X in that slot, `w` = wait.

## Use

```powershell
python flyers/extension_bank/lookup.py --family N3 --target mmmww
python flyers/extension_bank/lookup.py --action pull --max-load 6 --both-orders
python tools/extension_contract.py flyers/extension_bank/n2/n2_05/before_natural.json --samples
```

`index.json` holds, per entry: the canonical primitive key
(`family|C:carrier|S:power|action@slot|T:targets`, all words rotated so the
target's smallest rotation comes first), source flyer, ports (role, word, original
block coordinate, per-slot caps for inputs), recurrence mode, cell count, the
reference **endogenous max load** (natural piston actions only), and which
prescribed orders pass 80/80 RNG/phase samples.

Each entry directory: `candidate.flyer` (fixture), `drive.txt` (prescribed
strokes: `tick x y z cap`), `before_natural.json` / `after_natural.json`
(contracts; only orders that pass are published), `samples_*.json`, `NOTES.md`
(provenance: kept bodies, which strokes are prescribed vs endogenous and why).

## Regenerated entries (2026-10-15)

190 N3 entries no longer store their fixture (186 on 2026-10-15, 4 more in later sweeps 2026-10-16): `index.json` marks them `"fixture": "regenerate"` and the entry
directory keeps only the problem (`problem.json`, `problem.flyer` = pinned bodies, `drive.txt`), `NOTES.md`
and `REGENERATE.md`. Rule (user): an entry's fixture may go when our tools reproduce it in a few seconds;
entries we cannot reproduce stay. Test (`flyers/WIP/experiments/contract_solver_20261014/prune_bank.py`):
`contract-solve` (5 s, exact lookup off, the entry itself and every other stripped entry excluded from the
library) verifies all three orders x 80 samples at endogenous load <= the reference with seeds 1, 2, 3 and,
with the final binary, 1 and 4; the Python checker agreed on every answer. Regenerate one:

```powershell
target/release/contract-solve flyers/extension_bank/n3/n3_102/problem.json OUT --budget 5
```

Originals are in git history. Per-sample dumps (`samples_*.json`) are no longer tracked; verdicts are in
`index.json` (`orders_80_samples`) and `extension_contract.py --samples` regenerates them.

## N_k back links (2026-10-24)

[`nk_links/`](nk_links/README.md): abstract back-body link modules for the N_k constructor (looked up by hopper
count; rederived by `bank_links.py` in `flyers/WIP/experiments/nk_constructor_20261022`). Not simulator contracts.

## Scoring "best"

Prescribed input strokes are hard-capped and excluded from ranking. Rank by
endogenous max load, then number of actions at that max, then block count; keep
the max prescribed-input load as a Pareto axis.

## Status (2026-10-13)

All 14 entries are **reference fixtures** (the best known solution is the
reference). The zero-token search (`tools/src/bin/contract-search.rs`) found no
improvement on the N2 entries; apparent N4 improvements came from deleting glue
from the bodies themselves, an interface change the contract format does not
yet forbid. A frozen-body re-search is in progress; results land in
`flyers/WIP/experiments/extension_bank_20261012/contracts/<id>/search_frozen/`
and should be published (after Python-checker confirmation in every listed order)
by rerunning `flyers/WIP/experiments/extension_bank_20261012/publish_bank.py`.

Known limits: three contracts are one-order only (n2_04, n3_08, n3_09); n3_08/n3_09
are variants of n3_07's cluster; n3_10/n3_11 use bounded recurrence; n3_11 is not
minimised (54 cells). Build process and lessons:
`flyers/WIP/experiments/extension_bank_20261012/PLAN.md`.

## Own mmwmmw plate units (2026-12-08)

`n4_15` (Unit A) and `n4_16` (Unit AQ') are hand-built with `tools/spacetime.py`, not reference-derived: mmwmmw
plates driven by two prescribed mmmmww towers of opposite window parity (windows 1,2 and 4,5).  n4_15 moves one
plate with two rigid push-then-pull clamps (plate load 8); n4_16 adds a second plate of another class moved only by
hopper stickies (loads 20-23, a mechanism proof).  `n4_17` (2026-12-09) is the same two-plate job, 2-fold
symmetric, with hopper carriers shared between plates and towers: every body's load <= 15 (sim max action 14/15),
tower inputs capped at 14.  Build scripts and the analysis of which body sets can close into a
flyer: `flyers/WIP/experiments/mmwmmw_ext_20261208/` (NOTES.md, plates/); republish with `plates/publish.py`.
`n4_18` (Unit W3) drives all three mmwmmw classes P/Q/R from the three even-window towers W01/W23/W45 that every
3.333 screw has (n4_15..17 need an odd-window tower, which none of our engines has); each plate gets one Unit A
clamp, one rigid pull and one hopper carried by the next plate.  Max load 22 in both orders; tower caps 18/7/20.
`n4_19` (Unit S) does n4_15's job with square clamps: each tower is one glue cell holding a pusher and a sticky
side by side, powered by a single shared plate redstone block; towers load 3, plate 14 (no riders).  It is the clamp
used by `bank/pl18/twin_screw_mmwmmw_tailplate.flyer`.
`n4_20` (Unit L) is the first unit in which two mmwmmw bodies drive each other: plates X and Y of the same class
(rests 0,3) pull each other with hoppers they carry (slots 1 and 4), and two towers (windows 1,2 and 4,5) add one
sticky pull per plate (slots 2 and 5) and carry / power the hoppers while both plates rest.  Two plates of different
classes can never drive each other (a plate resting at r reaches only class r-1 or its own class), so this is the
smallest mutual mmwmmw pair.  2-fold symmetric; plates 19 cells (load 21-22), towers 3 cells (caps 7).
`n4_21` (Unit L4) is n4_20 with the plates' power moved off the plates: two extra power towers P1 / P4 (windows 1,2
and 4,5, like T1 / T4) carry one observer per tower sticky (P1 pulses at 4, 5, 0, 1 and its offset to T4 is unique
at T4's fire slot 4), so the plates keep only contacts and hopper carriers: plates 15 cells (load 16-18), towers
3 (caps 7), power towers 11 (caps 11).  Four tower inputs; 2-fold symmetric; 80/80 both orders.
`n4_22` (Unit A4, 2026-12-09) is n4_15 with a 4-cell plate.  The plate keeps its two contacts, the core cell
joining them and the pushers' redstone block, so every endogenous push and pull moves 4 blocks (n4_15: 7-8).
Each tower sticky is powered by a 2-block prescribed power body: PA `wmwmmm` and PB `mmmwmw`, RB + glue anchor,
caps 2.  The RB is 3,3,2,3,3,3 ahead of the contact from the fire slot on, so it meets the sticky only when it fires.
No single four-move word can power both stickies except the plate itself.  80/80 both orders.
`n4_23` (2026-12-09) is one body of the PL19 record ring (`bank/pl19/push_pull_mmwmmw_tight6.flyer`): a 13-cell
mmwmmw body moved only by its own pistons (push at 0, pull at 1, push at 3, pull at 4), each pusher 1 behind a
shared contact and its sticky 3 ahead.  Its pistons' rides on the successor (slots 2, 5) are prescribed, and the
predecessor's four pistons are kept as passengers, powered by the predecessor's two RBs kept as prescribed inputs.
Loads 17 / 19 / 17 / 19: the 6-rider pulls are what holds the ring at PL19.  80/80 both orders.
`n4_24` (Unit H, 2026-12-09) drives an mmwmmw plate with no mmmmww body.  The plate has Unit A's lanes, is moved
by its own four pistons and powered by its own two RBs.  It carries its pistons itself at u3-u4.  Two 6-cell helper
rods of the third four-move class carry them at u2, u3 and u5: H1 `mwmmmw` for lane A, and its 2-fold image H2
`mmwmwm` for lane B.  Plate 11 cells + 2 riders = 13 in every move, helpers 6-8.  80/80 both orders.
`n4_25` (Unit H2) is n4_24 with the pushers fired by an observer on each helper (H1 pulses at 1, 3, 4, 5 and its
offset to the lane-A pusher is 0 only at slot 1).  The plate's K@-1 becomes glue and the bridge goes: plate 8 cells,
every load <= 10, no mmmmww body.  80/80 both orders.
`n4_26` (2026-12-09) is the PL19 record ring relieved by helper carriers: each of the six ring bodies drops its K ext
and its S1 pusher pad (11 cells), and eleven 1-2 cell bodies of the wmwmmm word class carry the pushers at u2-u4
instead.  Ring loads 11 + 4 = 15 (PL19 ring: 13 + 6), 80/80 both orders.  The helpers are prescribed inputs; driving
them inside a closed flyer is the open step.

`n4_27` (2026-12-09) is the same PL19 ring with only its six front redstone blocks removed (12 cells, every carrier
and pad kept).  Twelve 2-cell front bodies of the wmwmmm word class (an RB and one glue cell each) power the ring's
stickies at their fire slots; they carry and push nothing.  Ring loads 12 + 6 = 18, 80/80 both orders, fails at 17.
The front is empty space, so a front engine that passes these RBs would close a PL18 flyer.

`n4_28` (2026-12-10) cuts every ring body of the PL19 ring to its cells at x <= 1 (9-10 cells: no own sticky
carrier, no sticky pads for the predecessor, no front RB; rear RB and all 24 pistons kept).  2-fold symmetric
prescribed front bodies (mostly 1 cell each, 30 connected pieces, words mmmwmw, mmwmwm, mwmwmm, wmmmwm, mwmmmw and
two 1-cell wmmwmm) carry the 12 stickies at u2-u5 and power them.  Ring loads 10 + 4 = 14, 80/80 both orders, fails
at 13.
`n4_29` (2026-12-10) puts both reliefs on one ring: n4_26's rear helpers (pushers' K ext and S1 pusher pad off the
ring) plus n4_28's front cut.  Ring bodies 7-8 cells (rear RB and all 24 pistons kept), 25 helper bodies of the
wmwmmm class (two 1-cell wmmwmm, none mmmmww) in 41 connected pieces, prescribed.  Ring loads 8 + 2 = 10, 80/80 both
orders, fails at 9.  Driving the helpers (behind and in front of the ring) is the open step.
`n4_30` (2026-12-10) is n4_27 with tower-word power bodies.  Each of the twelve 2-cell front bodies (RB + glue) is
an mmmmww-class word, one word per 2-fold sticky pair (all six rotations, each twice), placed 2-fold symmetrically
by backtracking.  Ring loads 18, 80/80 both orders, fails at 17.  Tower bodies are the ones that can carry a piston
alone, so this is the interface for a tower front engine.  That engine would need all six tower words; every
3.333 engine we have uses even windows only.
`n4_31` (2026-12-10) powers the same ring from four tower words only (wwmmmm, mmwwmm, mmmmww, wmmmmw), RBs and
observers, with same-word power cells merged into one body: 8 front bodies (each word twice, slime / honey images;
15, 6, 2 and 2 cells).  Ring loads 18, 80/80 both orders, fails at 17.  The four words close at slot level with one
more word (mwmwmm, rider floor 5), so its engine needs 10 bodies instead of n4_30's 12.
`n4_32` (2026-12-10) keeps the PL19 ring's redstone: each ring body sheds one front pad that rides in both of its
6-rider slots and gets one relink cell instead (13 cells, both RBs, all pistons).  The 12 sticky carries left open
are single slots at u2 / u3, taken by 1-2 cell front bodies of two words (mwmmmw, mmwmwm; 6 cells in all, no front
power).  Ring loads 18, 80/80 both orders, fails at 17.  The two words still need two more to close (K4, floor 5),
and X0Pb / X3Pb's carrier is enclosed by the ring, so n4_32 cannot be closed as built.
`n4_33` (2026-12-10) does the same on the rot90 12-ring: 13 cells + 5 riders per body, 24 single-slot sticky carries
by 16 one-cell front bodies of two even tower words only (wwmmmm, mmwwmm), rot90 symmetric, every carrier open to
the front by straight paths.  Ring loads 18, 80/80 both orders, fails at 17: the interface for an even-tower engine.
`n4_34` (2026-12-10) is n4_33 for the other tower phase (carriers mwwmmm, mmmwwm; an engine started one slot later
has the other parity, so both are interfaces for the same engines, at different cells): 16 one-cell bodies, rot90
symmetric, ring loads 18, 80/80 both orders, fails at 17.  Towers of one parity close at slot level with two more
words (floor 5), e.g. T1 T3 T5 + T0 + mmwmwm, or + a front mmwmmw-class body + a W word.
`n4_35` (2026-12-10) is n4_27's change on the rot90 12-ring: 12 front RBs removed (12 + 6 = 18), the 24 stickies
powered by 24 two-cell bodies of only three even tower words (T0, T2, T4; on the 6-ring X0Pb needed T5).  80/80 both
orders at 18, fails at 17.  These are mixed_screw_pl15's words, but its symmetry centre is half a block off the ring's.
`n4_36` (2026-12-10) is the 6-ring at 18 with a front of one tower parity (mwwmmm, mmmwwm, wmmmmw): X0 / X3 drop
their front RB, the other bodies shed a pad + relink, and 10 front bodies (14 cells) carry and power the rest.
80/80 both orders, fails at 17.  Its X0Pb carrier (2,2,1) is enclosed, as in n4_32.
`n4_37` (2026-12-10) is the 12-ring at ring load 17: each body sheds a front pad + relinks (n4_33) AND drops its
front RB (n4_35), 12 cells + <= 5 riders.  A front of only the three even tower words (T0, T2, T4) takes all of it:
16 one-cell carriers (T0, T2) + 24 two-cell power bodies (T0, T2, T4), rot90 symmetric, every one open to the front
(tfront/open12.py).  80/80 both orders at 17, fails at 16.  The lowest ring load with every ring piston kept.
`n4_38` (2026-12-10) is n4_37 with the 40 front bodies merged into 16 (per quarter one body per tower word and
material: T2 S 13 cells, T0 S 16, T0 H 1, T4 S 16; tfront/merge12.py).  80/80 both orders at 17, fails at 16.
`n4_39` (2026-12-10) is n4_37 with a light front: per quarter one power body per tower word, its two power cells
placed side by side (T2 4 cells, T0 4, T4 7; tfront/powopts12.py + pick12.py), plus the 16 one-cell carriers:
28 bodies, 76 cells, all power bodies open.  80/80 both orders at 17, fails at 16.
