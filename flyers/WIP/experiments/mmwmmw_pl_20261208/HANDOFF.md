# Handoff: mmwmmw back loop at 3.333 bps (branch mmwmmw-pl, 2026-12-09)

## Prompt for the next session
> Continue the mmwmmw push-limit work on branch `mmwmmw-pl` (do not push).  The record is PL19:
> `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` / `_tight12.flyer`.  Read
> `flyers/WIP/experiments/mmwmmw_ext_20261208/ptp/FLOOR.md` first.  It explains why push-then-pull rings of mmwmmw
> bodies stop at 13 cells + 6 riders.  Then read the last entries of `flyers/WIP/experiments/mmwmmw_ext_20261208/NOTES.md`.
> **The user ruled (12-09 20:25): YES, front bodies of other words may carry ring pistons, and this is the direction
> they WANT.**  Best lead: extension `n4_27` (`flyers/extension_bank/n4/n4_27`).  It is the PL19 ring with only its six
> front redstone blocks removed: 12 cells, load 18, and the only missing thing is 12 power pulses at the ring's
> stickies, given by twelve 2-cell front bodies (an RB + 1 glue each, wmwmmm-class words) that are still prescribed.
> The front is empty space.  Task: a front engine of the four words {wmwmmm, mmmwmw, mwmwmm, wmmmwm} (they power all 12
> stickies and close alone at slot level, rider floor 5: `python tools/slot_closure.py A=wmwmmm B=mmmwmw C=mwmwmm
> D=wmmmwm --assign`).  It must be a dense interlocked cluster like the PL19 ring (each hopper touches 2-4 bodies),
> not one body at a time (hring/drive.py fails that way).  Read NOTES.md 21:41 and 21:55 first.  Rear helpers
> (`n4_26`, load 15) are blocked by the lack of room behind the ring (cap 22 still fails).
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
