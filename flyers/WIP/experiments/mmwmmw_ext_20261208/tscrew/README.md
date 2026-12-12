# Six-tower screw (12-10, first attempt)

Why this exists: a tower front that powers all 12 stickies of the n4_27 ring needs all six tower words, each twice
(`../tfront/towerpow.py`, NOTES 05:09).  No engine we have uses all six tower words: they use even windows only.

Slot plan (`tools/slot_closure.py T0 T1 T2 T3 T4 T5 --assign`, rider floor 4, every piston rigid on its host):
T_v moves at v+2 (push fired v+2 on T_{v+2}), at v+3 (pull fired v+2, same host and lane), at v+4 (pull fired v+3 on
T_{v+3}) and at v+5 (pull fired v+4 on T_{v+4}).  Host-victim pairs differ by 2 or 3, so the contact graph is the
prism: triangles {0, 2, 4} and {1, 3, 5}, rungs 0-3, 2-5, 4-1.  The triangles cannot be 2-coloured, so slime / honey
leave two same-material pairs (here 2-4 and 1-5) whose lanes must not touch.

Pipeline (each run < 5 s):
- `gen6t.py LAYOUT`: home columns + three lanes per victim, contact at x 0, pistons;
- `rb6t.py`: one RB per piston, greedy;
- `cand6t.py` + `route6t.py`: carriers only;
- `tools/spacetime_join.py`: free-cell joins.

Results:
- **g3** (2x3 grid, spacing 3): all 24 pistons powered by 24 RBs.  Carriers only route at load 19 (12 cells, 8-9
  pieces per body, 0 errors).  Free-cell joins in four orders leave 1-3 bodies in 2-3 pieces, at loads 68-82.  The
  spacing-3 grid makes hosts reach across to the victims' lanes, as for the W screw.
- **g2** (spacing 2, lanes on shared columns stacked 6 apart in x): 21 glue contacts and 9 touches_unfired_piston
  before any carrier.  The grid is too crowded.

So a cheap six-tower screw needs a compact hand layout, with lanes between host and victim, shared host glue and
shared power.  Neither grid gives one.  Not continued tonight.

## Why a cheap six-tower screw is unlikely (counting, 05:18)
- Every tower body takes part in 6 directed lanes: 3 as victim (hosts v+2, v+3, v+4) and 3 as host (victims f-2,
  f-3, f-4).  Every lane column must touch both the host's and the victim's glue.
- A one-column body has 4 side columns.  So at least two sides hold two lanes each, stacked in x.  `embed.py`
  finds no grid embedding of the prism with one lane per side column (0 layouts, N = 5).
- One lane spans pusher (x0 - 1) to sticky (x0 + 2..5), so stacking doubles the body's x span.  A domino body (6
  sides) doubles the columns instead.
- Unstacked estimate per body: home column x -1..5 (7 cells, carriers of its 4 hosted pistons included) + 3 contact
  cells + power RBs for the 4 pistons hosted elsewhere (shared: >= 2) = 12 + 4 riders = 16.  Stacking or dominoes
  add ~5-7 cells, and the ring foot (RB + leg) adds 2 more.
- So a six-tower front host lands at about 21-25, not <= 18.  The tower route to a closed PL18 needs a different
  plan with fewer lanes per body, e.g. hoppers as in mixed_screw, whose even-only words this ring cannot use.

## Twelve bodies: the bipartite double cover (12-10 ~06:00, paper)
The ring front needs each tower word twice anyway (slime / honey rot180 images).  If every victim of copy S takes
its three hosts from copy H and vice versa (T_v,S <- T_v+2,H / T_v+3,H / T_v+4,H), the contact graph is bipartite
(S bodies only touch H bodies), 3-regular on 12 vertices, and the swap S <-> H is the ring's own rot180.  So the
same-material problem of the single screw (triangles 0-2-4 and 1-3-5 cannot be 2-coloured) disappears: every lane
joins a slime body to a honey body.  Each edge still carries two lanes (one each way) and each body is still in 6
lanes, so the side-column count above (4 sides, plus at most one lane in line with the body's own column) still
forces one stacked lane per body: about 12 + 4 = 16 unstacked, ~20 with one stacked lane, before the ring feet.
Not built.
Embedding: the double cover is the hexagonal prism (hexagon 0S 2H 4S 0H 2S 4H, hexagon 1S 3H 5S 1H 3S 5H, rungs
v <-> v+3).  It is planar, but with one body per column and lanes in shared side columns (bodies 2 apart), the
inner hexagon fits a 2 x 3 block while the outer one must enclose it: its perimeter at spacing 2 is 14 steps, not 6,
so outer bodies become long plates.  No cheap layout found on paper.
