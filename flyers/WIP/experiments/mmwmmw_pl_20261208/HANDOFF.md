# Handoff: mmwmmw back loop at 3.333 bps (branch mmwmmw-pl, 2026-12-09)

## Prompt for the next session (updated 12-10 10:54)
> Continue the mmwmmw push-limit work on branch `mmwmmw-pl` (do not push).  The strict record is PL19:
> `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` / `_tight12.flyer` (a closed ring of mmwmmw bodies).  Read
> `flyers/WIP/experiments/mmwmmw_ext_20261208/ptp/FLOOR.md` first: sections 1-6 say why the ring alone stops at 19;
> section 7 covers front bodies of other words (what closes, what fails, what PL18 would need).
> **User ruling (12-09 20:25): front bodies of other words may carry ring pistons; this is the direction they WANT.**
> Engine-towed plates do not count.
> Best extensions (`flyers/extension_bank/n4/`, 80/80 both orders, front bodies prescribed):
> - n4_27: ring load 18, needs only 12 power pulses;
> - n4_30: the same ring powered by twelve 2-cell tower-word bodies, one tower word per sticky pair (the interface
>   a tower front engine would drive);
> - n4_31: the same ring powered by 8 front bodies of only four tower words (T0, T2, T4, T5; same-word power cells
>   merged); its engine needs these 8 + a mwmwmm pair at slot level (floor 5), or + T1 / T3 pairs (all rigid);
> - n4_32: the ring keeps both RBs (front pad shed + one relink cell, 13 + 5); 12 single-slot sticky carries by 6
>   front cells of two words.  Not closable as built: the X0Pb / X3Pb carrier cell is enclosed for every word
>   (s1t/encl.py);
> - n4_33: the 12-ring version of n4_32: 24 single-slot carries by 16 one-cell bodies of two even tower words
>   (wwmmmm, mmwwmm), rot90 symmetric, all open to the front.  This is the cleanest interface for a front engine:
>   a tower (self-timed, mixed_screw-like) engine whose T0 / T2 bodies reach those 16 cells;
> - n4_34: n4_33 for the other tower phase (T1 / T3 carriers at other cells).  Tower parity is relative: an engine
>   started one slot later has the other parity, so any tower engine can serve either.  The 8 T3 cells sit inside the
>   ring's hollow, the 8 T1 cells outside its corners (NOTES 07:11), so the front must be many small bodies;
> - n4_35: the 12-ring without its front RBs (12 + 6 = 18), its 24 stickies powered by 2-cell bodies of only T0,
>   T2, T4 (mixed_screw's words), all open to the front (tfront/open12.py); mixed_screw's centre is half a block off;
>   n4_36: the 6-ring at 18 with odd towers only (X0Pb carrier enclosed);
> - n4_37 (best interface): the 12-ring with both changes (pad shed + relink AND front RB dropped), ring load 17;
>   40 rot90 front bodies of only T0, T2, T4 (16 carriers + 24 power), all open; 80/80 both orders, fails at 16;
> - n4_38: n4_37 with the front merged into 16 bodies (4 per quarter: T2 S, T0 S, T0 H, T4 S; tfront/merge12.py);
> - n4_39 (best start for a drive): n4_37 with light power bodies (4-7 cells, one per word per quarter) + 16 carriers;
> - n4_28: ring load 14;
> - n4_29: ring load 10.
> Closing any of them needs a driven front at load <= 18.  Known so far:
> - W-class engines exist but are expensive: `bank/pl56/wmwmmm_screw6` (screw6w/README.md, counting >= 19).
> - mixed_screw_pl15 powers <= 6 of n4_27's 12 stickies (tfront/).
> - Every sticky can be powered by a 2-cell tower body; with observers allowed, T0, T2, T4 cover all but X0Pb / X3Pb,
>   which need T5 (tfront/pow2.py).  Front pad sheds relink with one cell (s1t/relink.py) but leave X0Pb's carrier
>   enclosed, so the front RB is still the cell to drop.  n4_27's power cells are open to the front
>   (tfront/powopen.py).
> - Every front that closes needs >= 4 W words (K4, floor 5) or tower sets with extra words; the ring's light-slot
>   spare never helps (contact_plans.py --cap); no 2- or 3-word set closes; a one-sheet-per-body W cluster has no
>   layout (screw6w/sheet4.py).  Two 4-body clusters (one per half ring, no time shift) escape the K4 layout argument;
>   the open question is whether a W body fits in <= 13 cells at 5 riders.
> - Towers of one parity close at slot level only with two more words (floor 5, contact graph K5 minus an edge):
>   T1 T3 T5 + T0 + mmwmwm (or rotations), or + a front mmwmmw-class body + a W word.
> - The ring cannot carry its own open duties: a duty slot is the first slot of the spare body's two-slot run, so
>   the sticky is charged again in its heavy slot (load 19, s1t/ringself12.py).  A second ring in front fails the
>   same way.
> - A six-tower screw with the rigid slot plan puts 6 lanes on each body's 4 sides, an estimated 21-25 per host
>   (tscrew/README.md).
> - Pusher pools (ring with push-push, both pushers powered by the owner's RB over a window, random order) are
>   legal in the sim; a 12-cell body template exists on paper, but its foreign carrier cells cost 4 more per body
>   (x-offset obstruction around the class cycle, for successor and predecessor providers; NOTES 07:13-10:14).
> - The 12-ring cannot power itself with one RB per body (hring/rbshare.py, NOTES 10:13).  Evidence re-run 10:15:
>   PL19 rings pass at 19 and fail 80/80 at 18; n4_32..n4_34 80/80 both orders.
> - **Most promising (12-10 10:53):** n4_37's ring (12 cells, riders 3-5 per slot) with an even-tower front closes
>   at slot level at 3 riders per front move if the ring may go to 18 (6 riders) in its heavy slots, carrying front
>   hoppers there (`tools/slot_closure.py ... --given M0,M1,M2 --cap ...`, command in NOTES 10:53); at 17 it does not.
>   The work left is geometric: one light front body per word and quarter (n4_38's are 13-16 cells, too heavy for
>   3 riders + their ring carries; the essential cells are 4-6 per body), with lanes for those hoppers.
>   Checker gaps to keep in mind (README, spacetime.py): only glue sticks; glue next to a non-firing piston sticks.
>   Spec (NOTES 11:02): separate carrier bodies cannot be driven at ring load 18 (slot level), so per quarter one
>   body per word: T2 <= 14 cells (n4_38: 13, fits), T4 <= 15 (n4_39: 7), T0 with both Pb carriers + X1Pb RB + X2Pb
>   observer <= 14 (n4_38 has 16 with one carrier): the T0 body is the open part.
>   **Update 11:07: closed negatively.**  With rider caps the T0 body may have 16 cells, but its Steiner bound is 18
>   (tfront/t0steiner.py) and a split T0 has no slot assignment.  **But (11:12)** on the same cells with T4 carrying
>   the Qb, T0 X0Pb and T2 X1Pb (s1t/s12norb_t4.pkl) the bounds are T0 10, T2 12, T4 14, all <= 15 (rider caps 3/3/3
>   close at slot level).  Built one after another they clash (tfront/stbound.py --build).  NEXT: a joint layout of
>   the three bodies per quarter (fix T2's scarce power cells first: X1Qb has 3 options, X0Qb 6), then sim at 17.
>   11:13: greedy orders fail (T2 then T4: T4 >= 19; T4 then T2: X1Qb power unreachable); an exact joint search of
>   the three trees is the remaining test.
> Open ideas: hopper-based tower plans with fewer lanes per body; helper drives whose lanes are designed with the
> ring.  Tools: `tools/contact_plans.py`, `tools/slot_closure.py`, `tools/spacetime_join.py` (free-cell joins),
> `tools/spacetime_route.py`.
> Rules: every search <= 5 s and sequential, no subagents, hand design first, run `date` in its own call before
> writing any time.

## State
- **Strict record:** a closed ring of mmwmmw bodies, PL19, 80/80.  It fails all 80 samples at PL18.
- **The 19:** each body has 13 cells and up to 6 riding pistons.
  - The 6 is a race: two of the pistons are also on the successor, and the load is 17 if the successor moves first.
  - No way found to fix the order of that race (FLOOR.md section 4).
- **Valid carry segments** (`tools/carry_table.py`):
  - owner {3,4}, successor {2} and {4,5}, predecessor {2,3};
  - predecessor {5} is invalid (fire-slot drag).
- **Covers below 4/6/4/6** all need predecessor {2,3} cells, which have no cheap home (FLOOR.md section 3).
- **Extensions added today** (`flyers/extension_bank/n4/`), all 80/80 in both orders:
  - n4_21: two mutually driving plates, powered by observer towers;
  - n4_22: 4-cell plate whose stickies are powered by prescribed power bodies;
  - n4_23: one body of the PL19 ring;
  - n4_24 / n4_25: an mmwmmw plate with no mmmmww body; n4_25 has every load <= 10.
- **Not counted (user ruling 12-09):** `bank/pl18/twin_screw_mmwmmw_tailplate.flyer`, a plate towed by mmmmww engines.

## User ruling (12-09 20:25)
"May front bodies of other words carry the ring's pistons?"  **"YES!!! 100% yes!! in fact, this is what I WANT you to
do."**  So helpers of other words (mwmmmw, mmwmwm, ...) that carry ring pistons are the main direction.  Plates
towed by complete mmmmww engines still do not count.  Earlier estimate to beat: a closed 3-body helper version
was >= 20 (`../mmwmmw_ext_20261208/closedH/`), so helpers need a cheaper design than that.

## Status 12-09 21:13
- **n4_26** (`flyers/extension_bank/n4/n4_26`): the PL19 ring with 11 small helper bodies of the wmwmmm word class.  Ring
  bodies have 11 cells and load 15, 80/80 in both orders.  The helpers are prescribed inputs.
- **Closing it** (helpers move themselves) is the next task.  The first greedy attempts (`../mmwmmw_ext_20261208/hring/drive.py`)
  drive one helper but overload ring bodies (max 20).  The plan and the counts are in `../mmwmmw_ext_20261208/NOTES.md`
  (~21:13): place helpers in local groups that drive each other.

## Status 12-09 21:55
- Rear helpers (n4_26): drives accumulate to 2 of 11 helpers at cap 18 and 4 of 11 at cap 20; the rest fail even at cap
  22.  Half strips, ring-only repair and two rings carrying each other all stay at 19 or cover too little.
- **n4_27** (front power): ring bodies 12 cells, load 18, 80/80 both orders, fails at 17.  The ring cannot power
  itself with one RB per body (hring/rbshare.py).  A front engine passing 12 RBs would make a closed PL18 flyer.
- A front of mmmmww towers could also pass the RBs (each mmmmww-class word powers one 2-fold sticky pair).  Ask the user
  before using one: mmmmww engines towing the back are banned, and power-only use was not asked about.

## Status 12-10 00:50
- **n4_28** (`flyers/extension_bank/n4/n4_28`): ring bodies cut to x <= 1 (9-10 cells); prescribed front bodies carry
  and power the 12 stickies; ring load 14, 80/80 both orders.  Build: `hring/frontstrip2.py` (2-fold symmetric, ~2 s).
- **n4_29** (`flyers/extension_bank/n4/n4_29`): n4_26's rear helpers + the n4_28 cut: ring bodies 7-8 cells, **load 10**,
  80/80 both orders.  41 prescribed helper pieces (25 bodies).  10 is this family's end: the 2 riders are the ring links
  and the rear RB cannot move to a helper (NOTES 00:44).
- Closing any of them needs the helpers driven.  Every 3.333 engine we have is tower class with one window parity, a
  tower front powers only half the stickies, and only tower words can carry a piston alone (NOTES 00:42).  A front
  engine has to share carriers with the ring (the ring now has 8 spare load), in a dense cluster.
- Sim tip: an exported input body must be one connected piece (hring/run_fs1.py splits them); `tools/spacetime_trace.py`
  shows the first slot where the sim differs from the model.

## Status 12-10 01:37
- wmwmmm-class engines (screw6w/, feng/): no connected design below 19.  The grid router reaches carriers-only 15 but
  never connects; the PL19 tight layouts leave no carrier for the sticky fired at 4-k one slot before it fires.
- Contact graphs (tools/contact_plans.py): six-phase screw octahedron (floor 4), prism without offset 1 (floor 5,
  mirror layout possible, rot180 not); 4-word front K4 (floor 5), K4 - AB (floor 7, rot180 possible).  Sheets (each
  body one x level) are impossible (screw6w/sheet1d.py).

## Status 12-10 02:10
- First closed W-class engine: banked `flyers/bank/pl56/wmwmmm_screw6.flyer`.  It is a six-phase screw of all six
  wmwmmm rotations, 80/80 at PL56, fails at 55.  Built from the carriers-only grid skeleton (`screw6w/w6_3_up_nocon0.pkl`,
  load 15) by glue joins over precomputed free cells (`screw6w/free6.py`, `joinfree.py`; each run < 1 s).  It is
  expensive: each skeleton body needs a Manhattan MST of 23-28 join cells.  Other grids join at 63-76, and a cube-face
  layout has no 2-fold symmetry.  So the W-class front cannot get below 19.  screw6w/README.md has the details.
- Two tower engines in front of the n4_27 ring do not beat one: the engines are 12 x 17 against a 6 x 5 ring face
  (NOTES 02:07).
