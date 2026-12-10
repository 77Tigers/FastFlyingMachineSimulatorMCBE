# Handoff: mmwmmw back loop at 3.333 bps (branch mmwmmw-pl, 2026-12-09)

## Prompt for the next session
> Continue the mmwmmw push-limit work on branch `mmwmmw-pl` (do not push).  The strict record is PL19:
> `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` / `_tight12.flyer` (a closed ring of mmwmmw bodies).  Read
> `flyers/WIP/experiments/mmwmmw_ext_20261208/ptp/FLOOR.md` (why the ring alone stops at 19), then the entries of
> `flyers/WIP/experiments/mmwmmw_ext_20261208/NOTES.md` from 12-10 00:29 on.
> **User ruling (12-09 20:25): front bodies of other words may carry ring pistons; this is the direction they WANT.**
> Best extension: `n4_29` (`flyers/extension_bank/n4/n4_29`): ring bodies 7-8 cells, load 10, 80/80 both orders,
> with 25 prescribed helper bodies (wmwmmm-class words, 41 pieces) that carry and power everything else.  The open
> problem is driving the helpers (a closed flyer below 19).  What is known about that:
> - only tower words (mmmmww class) carry a piston alone; every 3.333 engine we have is tower class with one window
>   parity, so one tower engine powers half the ring's stickies (NOTES 00:42);
> - `python tools/contact_plans.py WORDS... [--forbid A-B]` gives the rider floor of a word set with exact
>   single-cell carriers and the contact graph the plan needs.  The 4-word front {wmwmmm, mmmwmw, mwmwmm, wmmmwm}
>   needs K4 (floor 5) and the six-phase wmwmmm screw the octahedron (floor 4); neither has a 2-fold symmetric
>   layout with one body per (y, z) column, so such engines need bodies sharing columns at different x (NOTES 01:35);
> - suggested next step: local closure of the n4_29 helpers (per helper, plans whose carriers are only its spatial
>   neighbours), then place helpers where such plans exist.
> Rules: every search <= 5 s and sequential, no subagents, hand design first, run `date` before writing times.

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
