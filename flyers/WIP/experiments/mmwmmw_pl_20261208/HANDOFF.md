# Handoff: mmwmmw back loop at 3.333 bps (branch mmwmmw-pl, 2026-12-09)

## Prompt for the next session
> Continue the mmwmmw push-limit work on branch `mmwmmw-pl` (do not push).  The record is PL19:
> `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` / `_tight12.flyer`.  Read
> `flyers/WIP/experiments/mmwmmw_ext_20261208/ptp/FLOOR.md` first.  It explains why push-then-pull rings of mmwmmw
> bodies stop at 13 cells + 6 riders.  Then read the last entries of `flyers/WIP/experiments/mmwmmw_ext_20261208/NOTES.md`.
> **The user ruled (12-09 20:25): YES, front bodies of other words may carry ring pistons, and this is the direction
> they WANT.**  Start from extension `n4_26` (`flyers/extension_bank/n4/n4_26`): the PL19 ring at load 15, with
> eleven 1-2 cell wmwmmm-class helpers that are still prescribed.  The task is a closed flyer: the helpers must drive
> themselves.  Read `flyers/WIP/experiments/mmwmmw_ext_20261208/NOTES.md` 20:44-21:16 first.  Slot level allows
> <= 5 riders on every body.  The greedy local drives in `hring/drive.py` fail because there is no room behind
> the ring, so place helper cells and helper lanes together (router-style), or pick a ring layout with room
> behind each body.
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
