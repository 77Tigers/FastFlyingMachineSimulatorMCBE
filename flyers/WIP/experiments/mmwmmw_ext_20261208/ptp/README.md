# ptp/ - push-then-pull closed mmwmmw rings (3.333 bps)

Strict record: PL19, `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` (2-fold 6-ring, 106 blocks) and
`flyers/bank/pl19/push_pull_mmwmmw_tight12.flyer` (rot90 12-ring), both 80/80 (see PL19 below). The earlier PL20 versions are
in `flyers/bank/pl20/`. Rings come from `RELAX=1 SEP=2 python tightR.py 6 2000`, geometry via `ringgeo.py`. The 12-ring is a closed loop of 12
mmwmmw bodies (rot90 geometry, classes 0/1/2 repeating). Each body pushes itself with its own pistons, and its
ring neighbours carry those pistons. History and every failed variant are in `../NOTES.md` (12-09 entries).

## Body template (gen2.py `build`)
- Lanes P and Q are diagonal neighbours of the core column K. The free column is S = P + Q - K.
- Each body has two runs. Each run is a pusher at x0-1 and a sticky at x0+3, with the contact at x0.
  - The P run fires at slot r+1.
  - The Q run fires at slot r+4.
- The core column is RB, G, G, G, RB at x0-1 .. x0+3.
  - The RB at x0-1 powers both pushers.
  - The RB at x0+3 powers both stickies.
- The router adds two kinds of cells:
  - K ext (K at x0-2), which carries the body's own pushers in slot f+3.
  - Pads in the predecessor's S column, which carry the predecessor's runs (forced in f+5, optional in f+2).
- Tight link: the successor's K touches the predecessor's S.

## Rebuild the record (every python run < 5 s, about 1 minute in total)
```bash
cd flyers/WIP/experiments/mmwmmw_ext_20261208/ptp
RELAX=1 python chainL.py 4 3          # rot90 rings of 3-body tight segments -> chainF4L3r.json (committed)
CHAIN=chainF4L3r.json SFX=r bash pipe90x.sh 0 0,1,0    # route + rot90-tied descent -> p90r_0_0_1_0.pkl
python fly6.py p90r_0_0_1_0.pkl 20    # export a flyer for each of the 6 start slots + simulate
python ../../../../../scripts/bank_add.py out_fly/p90r_0_0_1_0_L20_s0.flyer --name NAME --limit 20   # 80/80 audit
```
- XS 0,1,0 gives bodies 13/14/13 (216 blocks). The banked flyer is XS 0,0,0 (13/14/14, 220 blocks).
- Both reach 200 blocks in 600 ticks at PL20 and fail at PL19.
- `RELAX=1` lets lanes of different bodies touch. Without it, tight chains are straight (`tight.py`), and closed
  rings need corners, which put the ring at PL22.

## Analysis tools
| script | use |
|---|---|
| `riders.py PKL [X0,X1,X2]` | cells and riders per slot of each body |
| `touch.py PKL BODY` | which cell of a body touches which moving piston, per slot |
| `carriers.py`, `relx.py` | who may carry each need; relative x of forced / optional carries per XS |
| `tightR.py N`, `chainL.py`, `chainM.py`, `tight.py` | tight ring / chain enumerators and the straight-chain proof |
| `rip12m.py PKL IDX K[,K] CAP` | coordinate descent; env MAXLOAD, CAPK, CONN=0, DUMP, CORE=rb (free core glue) |
| `r12.py IDX R CAP XS` | first routing of a ring geometry (env MAXLOAD, FIRST, OWNR, NEAR, XR) |
| `sweep_t.sh IDX...` | contact-offset (XS) sweep on tight layouts |

## PL19 (current record)
- Banked: `flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer` (6-ring, 106 blocks) and `push_pull_mmwmmw_tight12.flyer`.
  Both pass 80/80 at PL19 and fail at PL18.
- Method: route as above, then run free-core rips with a load cap. Only contacts, pistons and RBs stay fixed:
  ```bash
  cp p90six_2_0_0_0.pkl s19.pkl   # from: RINGJ=tightR_6.json SFX=six bash pipe90x.sh 2 0,0,0
  CORE=rb OWNR=3 NEAR=2 XR=2 RINGJ=tightR_6.json XS=0,0,0 MAXLOAD=19 FIRST=1 python rip12m.py s19.pkl 2 0,1,2 30
  ```
  The rip sits at about 4.7 s, so it saves on about one run in two. Repeat it.
- 12-ring: on `p90t_0_0_0_0.pkl`, rip type 2 and then type 1 with the same environment (`CHAIN=chainF4L3r.json T90=1`).
- Why it works: with CORE=rb only contacts, pistons and RBs are fixed. The router then picks the two joins that each body
  needs: K@1 plus one pad-column cell (X0), or pad-column cells instead of K@1 (X1). Every body is 13 cells + 6 riders.
- The 6-rider slots are explained in ../NOTES.md (~15:06-15:21). That rider analysis still holds. The old claim
  "20 is the floor" was wrong, because it assumed a fixed 5-cell core.
- PL18 needs 12 cells or 5 riders. Load-cap-18 rips of the 6-ring are infeasible.
- Full floor argument: `FLOOR.md`. Carry segments (`tools/segs_of.py`, `segcover.py`, ../NOTES.md ~18:18-18:24): every piston uses owner O{3,4} plus
  successor pads S{2} and S{4,5}, giving riders 4/6/4/6. Covers with 4 or 5 riders need predecessor carriers in the
  owner's S column, and the column argument shows no tight ring can host them for fewer cells than they save.
