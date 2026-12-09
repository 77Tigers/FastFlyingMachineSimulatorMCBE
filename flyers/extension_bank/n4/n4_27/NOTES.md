# n4_27  PL19 ring with no front redstone: six mmwmmw ring bodies at load 18, stickies powered from the front (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontsingle.py (+ run_fs1.py).
Start: the banked PL19 ring bank/pl19/push_pull_mmwmmw_tight6.flyer (13 cells = 11 glue + 2 RBs, up to 6 riders).
Each ring body drops its front RB (the block that powers its two stickies at their fire slots): 12 cells, and no
carrier or link duty is lost, so the ring keeps every piston, carrier and pad; only 12 power pulses are missing.
Twelve 2-cell front bodies (an RB beside one sticky's base side at its fire slot + one glue cell) supply them.
Words from the wmwmmm class only (wmwmmm x4, mwmmmw x4, mmmwmw x2, wmmmwm x2): no front body carries or pushes
a ring block, and none is of the mmwmmw or mmmmww class.
Ports: the 12 front bodies are prescribed inputs (caps 4, sim loads 2); the six ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18 (sim whole max action 18; fails at 17, push limit).  PL19 ring: 19.
The ring alone cannot do this: removing all 12 RBs and adding back one RB or observer per body (hring/rbshare.py)
covers at most the body's own two pistons, so a self-powered ring needs 13 cells.
Open: a closed flyer needs the front bodies driven (a front engine that passes these 12 RBs; the front is empty).
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontsingle.py fs1.pkl && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_fs1.py 18 --samples
