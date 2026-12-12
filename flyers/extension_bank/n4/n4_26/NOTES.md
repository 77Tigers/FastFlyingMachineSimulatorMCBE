# n4_26  PL19 ring relieved by helper carriers: six mmwmmw ring bodies at load 15 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/build_v1.py (+ v1.py, v1sym.py, fix1.py, run_v1.py).
Start: the banked PL19 ring bank/pl19/push_pull_mmwmmw_tight6.flyer (13 cells + up to 6 riders per body).
Each ring body drops its K ext (own pushers at u3-u4) and its S1 pusher pad (predecessor's pushers at u2): 11 cells.
Eleven 1-2 cell front/helper bodies of the wmwmmm word class (wmwmmm, mmmwmw, wmmmwm, mmwmwm, mwmmmw) carry the
pushers there instead; one word per fire slot gives a single contact for u2-u4.  The ring keeps its S1 sticky pads
and S2 pads (ring links stay).  2-fold symmetric (x, 5-y, 2-z).
Ports: the 11 helpers are prescribed inputs (caps 8, sim loads <= 6); the six ring bodies are natural outputs.
Loads: ring bodies 11 + <= 4 riders = 15 (sim whole max action 15; fails at 14).  PL19 ring: 19.
Open: the helpers still need their own drive for a closed flyer (slot level: the six wmwmmm-class words close
alone, rider floor 4; tools/slot_closure.py).
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/build_v1.py && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_v1.py 15 --samples
