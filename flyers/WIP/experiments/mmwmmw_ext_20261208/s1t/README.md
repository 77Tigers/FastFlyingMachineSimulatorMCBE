# s1t: lowering a PL19 ring body to 5 riders by shedding one cell (extensions n4_32, n4_33)

A PL19 ring body has 13 cells (11 glue + 2 redstone blocks) and up to 6 riders.  Its two 6-rider slots share
riders that sit on single cells.  If one such cell goes, the body has 5 riders in every slot.  Each run below
takes < 5 s.

## Files
| file | what it does |
|---|---|
| `shed1.py` | lists the single cells of `../ptp/pl19_six.pkl` whose removal lowers the body's worst rider count, and whether the body stays connected |
| `relink.py` (`relink_env.py`: `RING=PKL`) | for each shed that splits the body, the single new glue cells that relink it with no new checker error |
| `relbase.py a` | the 6-ring with one shed + relink per body (13 cells, worst 5 riders); writes `relbase_a.pkl`, lists the open duties |
| `relbase12.py` | the same on the rot90 12-ring `../ptp/pl19_t12.pkl`; writes `relbase12.pkl` |
| `carry1.py --pkl P [--all] [--words ..]` | the 1-cell carrier bodies (word, material, side) that fix each open duty |
| `one.py PKL WORD MAT x,y,z ...` | which duties a given set of helper cells fixes |
| `relhelp.py` / `relhelp_t.py` | n4_32's helper cells (W words / tower words) on `relbase_a.pkl` |
| `greedy12.py`, `sym12.py` | carriers for the 12-ring: greedy, and rot90 symmetric with images (n4_33) |
| `ringself12.py` (`ONLY=duty@slot,..`) | can the 12-ring carry its own open duties?  one cell added to a ring body (with rot90 images) plus one dropped; best load 19 (NOTES 07:09) |
| `norb12.py` | `relbase12.pkl` with every front RB (R at x == 3) removed: `relbase12_norb.pkl`, ring load 17 (n4_37) |
| `hyb6.py` (`DROP=X0`, `CH=b`) | 6-ring: some bodies drop the front RB, the rest shed a pad + relink; DFS over 1-2 cell odd-tower options with 2-fold images (n4_36) |
| `open6.py PKL K` | is a 2-fold front body open to the front?  BFS over cells that add no checker error |
| `encl.py`, `encl_env.py` | is a carrier cell enclosed?  BFS over cells where one more glue cell of that body adds no checker error |
| `base.py`, `combo.py` | the earlier pad-removal variants (12 cells + 5 riders, rear sheds only) |

## Results (NOTES.md 12-10 05:45-07:04)
- Every front pad shed splits the body, but one new glue cell relinks it (`relink.py`).  Each body then stays at 13
  cells with 5 riders and keeps both RBs and all of its pistons.
- **n4_32** (6-ring): 12 single-slot sticky carries at u2 / u3, taken by 6 front cells of two words.  Ring load 18,
  80/80 both orders.  It cannot be closed: X0Pb / X3Pb's carrier cell faces the ring's centre and is enclosed for
  every word.
- **n4_33** (12-ring): 24 carries by 16 one-cell bodies of only two even tower words (wwmmmm, mmwwmm), rot90
  symmetric.  Every carrier is open to the front, with straight paths to x = 9.  Ring load 18, 80/80 both orders,
  fails at 17.
- **n4_34**: the same 24 carries for the other tower phase (mmmwwm, mwwmmm; an engine started one slot later; `sym12.py s12odd.pkl --words mwwmmm,mmmwwm,wmmmmw`),
  80/80 both orders at 18, fails at 17.  Odd towers close at slot level with two more words (floor 5).
- **n4_37** (10:36): both changes on the 12-ring (`norb12.py`, then `RING=relbase12_norb.pkl python sym12.py s12norb.pkl`,
  then `../tfront/pow12sym.py` with `RING=../s1t/s12norb.pkl --words T0,T2,T4`): ring 12 cells + <= 5 riders = 17,
  front 16 carriers (T0, T2) + 24 power bodies (T0, T2, T4), all open.  80/80 both orders at 17, fails at 16.
- The ring cannot carry these duties itself: a duty slot is the first slot of the spare body's two-slot run, so
  the carried sticky is charged again in the next (heavy) slot: load 19 (`ringself12.py`).
- Closing n4_33 needs an even-tower engine whose T0 / T2 bodies reach all 16 cells.  Even towers do not close at slot
  level, so the engine would have to be self-timed, like mixed_screw_pl15.  The cells are spread over the 12 x 12
  ring face, so the engine's carrier bodies would carry 4 fingers each.
