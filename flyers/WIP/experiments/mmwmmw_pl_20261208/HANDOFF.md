# Handoff: mmwmmw back loop at 3.333 bps (branch mmwmmw-pl, 2026-12-09)

## Prompt for the next session
> Continue the mmwmmw push-limit work on branch `mmwmmw-pl` (do not push).  The record is PL19:
> `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` / `_tight12.flyer`.  Read
> `flyers/WIP/experiments/mmwmmw_ext_20261208/ptp/FLOOR.md` first.  It explains why push-then-pull rings of mmwmmw
> bodies stop at 13 cells + 6 riders.  Then read the last entries of `flyers/WIP/experiments/mmwmmw_ext_20261208/NOTES.md`.
> Ask me whether front bodies of other words (driven by the ring, no engine of their own) may carry ring pistons.
> If yes, start from extension `n4_25` (an mmwmmw plate carried by wmwmmm-class helpers, every load <= 10).
> If no, the open directions are in FLOOR.md section 6.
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

## Waiting on the user
May ring-driven front bodies of other words carry ring pistons?  If yes, helpers can take the successor carries and
the ring bodies shrink (n4_25 shows the mechanism).  The PL is then set by the helpers' own pistons and power.
For a closed 3-body version that estimate is >= 20 (`../mmwmmw_ext_20261208/closedH/`), so a ring plus helpers
needs a better helper design than that.
