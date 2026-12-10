# wmwmmm-class engines (12-10): what the slot plans ask of a layout

Question: can bodies of the wmwmmm word class (the six rotations of wmwmmm, called W words here) form a closed
3.333 bps engine cheap enough to drive the n4_27 / n4_29 ring helpers below PL19?  Every 3.333 engine we have is
tower class (mmmmww rotations), and until 12-10 02:00 no closed W-class engine existed.

**First closed W-class engine (12-10 02:00): `bank/pl56/wmwmmm_screw6.flyer` (banked).** (the first engine made only of W-class bodies: a bodytrack scan of the bank's 3.333 flyers at 02:16 finds W bodies only in ab_push_pull_9body PL71/PL85, mixed with tower and mmwmmw bodies; 15 large flyers gave no words) It is a six-phase screw of all six wmwmmm rotations
(A0 wmwmmm, A1 mwmmmw, A2 wmmmwm, B0 mmmwmw, B1 mmwmwm, B2 mwmwmm), slime/honey alternating, 24 pistons, 3 RBs per
body, 2-fold symmetric (B_k = sigma(A_k)), 266 blocks.  It flies 3.333 bps with nothing else in the world: 80/80
samples at PL56 (`screw6w_pl56_samples.csv`), fails at PL55.  Bodies are 50/36/33 cells; the model load
(cells + riders) is exactly the sim PL.  So W-class engines exist; they are just expensive (see Router results).

## Word classes
A 3.333 body moves in 4 of 6 slots, so its two rests are:
- adjacent: tower words T0..T5;
- 3 apart: mmwmmw words M0..M2 (the ring);
- 2 apart: W words.

Only a tower body carries a piston alone (it rests exactly in the piston's frozen pair f, f+1).  A W body never does,
so every piston of a W engine needs two or three carrier cells from different bodies.

## Slot plans with exact carriers (`tools/contact_plans.py`)
A carrier is one glue cell at a fixed x in its body's frame.  It touches the piston at every slot start where their
x agree, also when that offset comes back later in the cycle.  It must not touch at the start of the fire slot while
its body moves.  CP-SAT picks push or pull and a cover per move, minimises the riders, and prints the contact graph:
the carrier-victim pairs the plan uses.

| word set | allowed contacts | rider floor | contact graph |
| --- | --- | --- | --- |
| six-phase screw R0..R5 | all | 4 | octahedron (offsets 1, 2) |
| six-phase screw | no offset 1 | 5 | prism (offsets 2, 3) |
| six-phase screw | no offset 2 | none | - |
| 4-word front {wmwmmm, mmmwmw, mwmwmm, wmmmwm} | all | 5 | K4 |
| 4-word front | no A-B | 7 | K4 minus A-B |
| 4-word front | no C-D | none | - |

Offset 2 is forced: R_k moves at its slot 5 right after a move, so that move is a pull fired at 4.  The last slot
before that pull fires has no carrier among offsets 0, +-1 and 3 (`plan3.py`).  This is also the uncovered need in
every PL19-tight layout (`cover6.py`, 74 clean skeletons).

## Planar argument
Take one body per (y, z) column.  Then the contact graph is drawn in the cross-section.  A 2-fold symmetry (rot180 or
mirror, body k -> its image) maps the drawing to itself, so it maps the outer face to itself.
- The octahedron has no face that k -> k+3 maps to itself, so there is no symmetric layout.
- K4's outer face is a triangle, and an involution of three bodies fixes one of them.  Bodies are never their own
  images, so there is no symmetric layout.
- The prism's quads are fixed, but k -> k+3 reverses their orientation, so a rot180 layout is impossible.  A mirror
  layout is impossible too.  The axis fixes every point on it, so no body may cross it: the body would share its
  crossing squares with its own image.  Across the axis a column faces only its image.  The image of R_k's lane is
  R_k+3's lane, so partner (offset 3) carriers never touch it.
- Hence the six-phase screw has no 2-fold symmetric planar layout for any plan, because every plan needs offset 2.
- K4 minus A-B: rot180 is possible (C-D through the centre).  A mirror layout is not (C-D is a partner contact).

So the cheap plans (octahedron at 4 riders, K4 at 5) need bodies that share columns at different x.  These are
bridges behind or in front of the lanes, and they cost cells.

Single-level sheets do not exist either: no screw-symmetric stack fits any push/pull template (`sheet1d.py`).  In
that stack each body's carriers are all at one local x, and every lane pierces every sheet.

## Router results
- 2x3 grid skeletons (`gen6w.py`): carriers alone route at load 15 (10 cells + 5 riders, CORE=rb, minload), but in
  ~10 pieces per body.  Connected routes are infeasible or time out.  Greedy joins (`join6.py`) climb 19 -> 28.
- Free-cell joins (`free6.py`, `joinfree.py`, 12-10 02:00): start from the carriers-only grid skeleton
  `w6_3_up_nocon0.pkl` (10 pieces per body, load 15).  Precompute each body's free cells: positions where one glue
  cell plus its sigma image adds no checker error (5 x-chunks, < 5 s each).  Then BFS over free cells only, from the
  body's main piece to the nearest other piece, add the path with its image, and re-check.  A cell that adds errors
  is banned and the BFS reruns.  Each join run takes < 0.5 s.  Order A1, A2, A0 connects all six bodies with 0
  errors at model load 56 -> banked `bank/pl56/wmwmmm_screw6.flyer`, 80/80 at 56.  Order A2, A0, A1 gives 61.  A0, A1, A2 leaves A2 cut
  off: its piece (2,1,0) is walled in by B0's join cells.  Rip-up and reroute of A0 from every root piece
  (`ripup6.py`, `--root`) gives 50-52 cells every time.  `prune6.py` drops 1 cell.  The skeleton's pieces are too far
  apart: ~40 join cells per body.  The Manhattan MST of each skeleton body's 10 cells already needs 28 / 26 / 23 join
  cells (A0 / A1 / A2), because each W body touches four others (octahedron) across the 2x3 grid.  So this layout
  family cannot go much below ~40.  CP-SAT with connectivity, warm-started from the PL56 design (`improve6.py`,
  candidates = free cells within R of the current cells), returns the hint unchanged at R=1.  With caps 52 (R=1) or
  54 (R=2) it finds nothing in 5 s.
- Other grid skeletons (02:06), carriers-only with CORE=full (compact core, NBUD=4): w6d1_3_up has 13 cells in 7-8
  pieces per body (load 18), and w6_3_right has 14 cells in 9 pieces (load 20).  CORE=rb is infeasible for both.
  Free-cell joins of w6d1_3_up in all six orders connect at load 63-76.  So the w6_3_up skeleton (56) stays the best.
- Compact skeletons (`compact6.py`, 02:15): limiting w6_3_up's carrier candidates to (y, z) distance <= R of the
  body's own template cells is infeasible for R = 1..4 (0.1-0.8 s each).  With all candidates the skeleton is the
  known load 15 in 10 pieces.  So the spread is forced: in the 2x3 grid every W body must carry pistons of bodies more
  than 4 columns from its own lanes.  The tighter grid w6_2_up fails already as a template: its RBs drag and
  mis-power neighbours (4 + 4 + 4 checker errors before any carrier).  (A CORE=full run of the same script took 28.5 s, over the 5 s cap; not repeated.)
- Cube faces for the octahedron (checked on paper, 02:04): A_k and B_k = sigma(A_k) would be opposite faces, so they
  never touch, and the other four are adjacent.  The trouble is the x-axis pair: both bodies sit in the centre (y, z)
  column, one in front and one behind, and they are a sigma pair.  But sigma keeps body-local x (shift DXS(k) in
  {-1, 0, 1}), and the two must be a lane length apart in x.  Six bodies have no 4-fold symmetry.  So a symmetric cube
  layout does not exist.  Shared columns must hold bodies that are not each other's images.
- PL19 tight layouts (`tight6`, `scan6.py`): the sticky fired at 4-k has no carrier one slot before it fires.

## Counting
A W body has 3-4 lanes and 3-4 power cells, and it supplies ~8 carrier cells per symmetric plan (fewer when one cell
touches two lanes).  The bridges come on top of that.  Against the PL19 ring's 13 cells + 6 riders, nothing here
points below 19.  With the 7-rider K4 minus A-B front, PL18 would need <= 11 cells per body.

## Files
- `plan.py` / `plan3.py`: screw-symmetric plans, 2 or up to N segments, offsets restricted.
- `gen6w.py`: the six-phase template (lane P push-then-pull, lane Q pusher + sticky), with `grid6` and `tight6` layouts.
- `cover6.py`, `scan6.py`, `need.py`, `join6.py`: coverage, layout scan, uncovered needs, greedy joins.
- `sheet1d.py`: the sheet stack in x only.
- `free6.py`, `joinfree.py`, `ripup6.py`, `prune6.py`: free-cell joins (above); `improve6.py` warm-started CP-SAT; banked as `bank/pl56/wmwmmm_screw6.flyer`, samples CSV `screw6w_pl56_samples.csv`.
