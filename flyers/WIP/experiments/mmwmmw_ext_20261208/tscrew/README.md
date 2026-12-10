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
