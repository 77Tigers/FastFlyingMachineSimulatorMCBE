# ptp/ - push-then-pull closed mmwmmw rings (3.333 bps)

Strict record: `flyers/bank/pl20/push_pull_mmwmmw_tight12.flyer` (PL20, 80/80) and its 2-fold 6-ring version
`push_pull_mmwmmw_tight6.flyer` (PL20, 80/80, 108 blocks; `RINGJ=tightR_6.json SFX=six bash pipe90x.sh 0 0,1,0`, rings from
`RELAX=1 SEP=2 python tightR.py 6 2000`, geometry via `ringgeo.py`). The 12-ring is a closed loop of 12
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

## Why 20 is the floor of this template
- Every body takes 6 riders in two of its slots:
  - its own run in f+4 (K ext and core G at x0+2),
  - the predecessor's forced f+5 run,
  - the predecessor's optional f+2 run.
- The contact offsets a of the three links in a class cycle sum to -5, so one body in three needs 14 cells
  (a = -1 gives 13).
- Taking a rider off a body puts it on a slot of another body that already has 6 riders. The ideal 4-rider plan
  needs pads on the successor's lanes, and those cost more than they save (`../ec/lat.py`, NOTES ~15:11-15:17).
