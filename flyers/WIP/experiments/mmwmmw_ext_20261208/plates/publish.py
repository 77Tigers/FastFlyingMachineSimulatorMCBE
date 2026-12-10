"""Publish the verified plate extensions into flyers/extension_bank (N4).  Rerun after rebuilding out_* dirs.
python publish.py [ID ...]   (no IDs: all entries)"""
import json, shutil, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[5]
BANK = ROOT / 'flyers/extension_bank'
HERE = pathlib.Path(__file__).resolve().parent

def rot(w, k): return w[k:] + w[:k]

ENTRIES = [
    dict(id='n4_15', src='out_unitA', cells=17, load=8,
         key_shift=1, carriers=['TA_in', 'TB_in'], targets=['P_out'], action='push@1',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitA.py --samples',
         notes='''# n4_15  Unit A: mmwmmw plate clamped by two towers (N4)   STATUS: PASS both orders, 80/80 each
Own design (not reference-derived), flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitA.py.
Plate P (class 0, word wmmwmm here; 7 cells: core column RB,G,G,G,RB + one contact on each side) is moved by two
rigid push-then-pull clamps: tower TA (mwwmmm, window 1,2) holds a pusher behind P's +y contact and a sticky 4
ahead in the same lane, both fired at slot 1 (push at 1, pull at 2); tower TB (mmmmww) does the same in lane -y at
slot 4.  P's two core RBs power all four pistons, each only in its fire slot (relative offsets 0,1,2,1,1,1).
P rests in the slot after each pull, so nothing races.  2-fold symmetric (rot180 about the core, +3 slots).
Ports: TA_in, TB_in prescribed (5-cell rods carrying the pistons, caps 8); P_out natural.
Endogenous loads: P 7-8 (plate cells + its contact pushes).  Needs one tower of each window parity: the even-window
engines (screw6, mixed_screw, hill_climb) cannot drive it (see the closure analysis in NOTES.md of the experiment).
'''),
    dict(id='n4_16', src='out_aq2', cells=48, load=23,
         key_shift=1, carriers=['T1_in', 'T4_in'], targets=['P_out', 'Q_out'], action='push@1',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_aq2.py --samples',
         notes='''# n4_16  Unit AQ': two mmwmmw plates from two towers (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/aq2.py (+ aq2_route.py, run_aq2.py).
P (class 0) = Unit A (n4_15).  Q (class 2, rests 2,5) sits on top of P and is moved only by hopper stickies:
QB2 / QA2 (fired 0 / 3, pull at 1 / 4, Q's own RBs) ride on P's two contacts - P is the only body that can carry a
fire-0 hopper in slot 5 - and Q5 / Q2 (fired 5 / 2, pull at 0 / 3) are powered by P's two observers (P pulses at
2,3,5,0) and carried by Q and P.  Asymmetric.  Glue routed by tools/spacetime_route.py (optimal for its box).
Ports: T1_in, T4_in prescribed (caps 12); P_out, Q_out natural.
Endogenous loads are high: P 19 cells (22-23 with riders), Q 18 (20-22).  It is a mechanism proof (second plate
without any rigid host), not a load record.
'''),
    dict(id='n4_17', src='out_aqa1', cells=52, load=15,
         key_shift=1, carriers=['T1_in', 'T4_in'], targets=['P_out', 'Q_out'], action='push@1',
         rebuild="D6MATS='{\"T4\": \"H\"}' D6ROD=line TCAP=14 python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_aq3.py d6pickaqa1 out_aqa1 --samples  (run inside plates/)",
         notes='''# n4_17  Unit AQ (symmetric): two mmwmmw plates from two towers, all loads <= 15 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: d6s.py (D6MODE=aq builder), aq3.py (module scans),
d6joint2.py (joint carrier CP-SAT), d6seq.py (body-by-body routing), d6pickaqa1.py + d6pickaqa1_sol.json (the answer),
run_aq3.py (export).  Same job as n4_16 at max load 15 instead of 23.
P (class 0) = Unit A (n4_15): clamped by T1 (push 1 / pull 2) and T4 (push 4 / pull 5), powered by P's core RBs.
Q (class 2, rests 2,5) sits 3 above P and is moved by four hopper stickies in two symmetric pairs:
  A0s fire 0 (pull Q at 1) powered by Q's own RB  <->  A0s' fire 3 (pull Q at 4);
  A5s fire 5 (pull Q at 0) powered by an observer on P (P pulses 2,3,5,0)  <->  A5s' fire 2 (pull Q at 3).
2-fold symmetric: (slot + 3, x + 2, y -> -y) maps P and Q to themselves and swaps the towers; every cell and
piston has its image.  All four bodies were routed with that symmetry tied; hopper carriers are shared between
the plates and the towers (towers carry 2-4 riders), which is what balances the loads.
Ports: T1_in, T4_in prescribed (honey 5-cell rods + 5 glue each, caps 14); P_out (slime), Q_out (honey) natural.
Loads (checker): P 13 cells (15 with riders), Q 11 (13-14), towers 10 (12-14); sim whole max action 14 (before_natural) / 15 (after_natural); tower input loads 11-14.
'''),
    dict(id='n4_18', src='../w3/out_ws12_1', cells=90, load=22,
         key_shift=2, carriers=['W01_in', 'W23_in', 'W45_in'], targets=['P_out', 'Q_out', 'R_out'], action='pull@4',
         rebuild="W3LAY='{\"P\": [[0,0],[1,0]], \"Q\": [[2,3],[0,1]], \"R\": [[-2,2],[0,-1]]}' python run_w3.py ws12_1 out_ws12_1 --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/w3/)",
         notes='''# n4_18  Unit W3: three mmwmmw plates behind the three even-window towers of a 3.333 screw (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/w3: w3.py (base: plates, clamps, rods; layout W3LAY),
w3j.py (module scan + load-estimate local search), w3seq.py / w3opt.py (body-by-body routing with rip-up),
ws12_1.py + ws12_1_sol.json (the answer), run_w3.py (export).
Why: every 3.333 mmmmww engine we have (screw6, openplus6, mixed_screw PL15/16/17) uses only the windows 0-1, 2-3, 4-5,
so n4_15..n4_17 (which need a window-1,2 tower) cannot be attached to them.  With even windows only, one or two plates
cannot be driven (a plate's last-carrier at f1 / f3 / f5 must itself be a plate), but all three classes together can:
  P (rests 1,4): clamp by W23 at f2, rigid pull f4 on W45, f5 hopper carried last by Q;
  Q (rests 2,5): clamp by W01 at f0, rigid pull f2 on W23, f3 hopper carried last by R;
  R (rests 0,3): clamp by W45 at f4, rigid pull f0 on W01, f1 hopper carried last by P.
Clamps are Unit A's push-then-pull pairs (pusher + sticky 4 apart in the host's lane, powered by the plate's RBs).
Ports: W01_in (wwmmmm), W23_in (mmwwmm), W45_in (mmmmww) prescribed, caps 18 / 7 / 20 = their model loads;
P_out, Q_out, R_out natural.
Loads (checker, cells + riders): P 17+3, Q 22, R 22, W01 18, W23 7 (5 cells), W45 20; sim whole max action 22 in
both orders.  Layout P (0,0) lane +y, Q (y 2, z 3) lane +z, R (y -2, z 2) lane -z; not symmetric (the three classes
are a 3-cycle, and 3-fold symmetry was avoided on purpose).
'''),
    dict(id='n4_19', src='out_unitS', cells=16, load=14,
         key_shift=1, carriers=['TA_in', 'TB_in'], targets=['P_out'], action='push@1',
         rebuild='python run_unitS.py --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)',
         notes='''# n4_19  Unit S: mmwmmw plate held by two SQUARE clamps; each tower is ONE glue cell (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitS.py (+ run_unitS.py).  Same job as n4_15 (plate P
rests 0,3; towers TA window 1,2 and TB window 4,5) with the tower cost moved into the plate.
Square clamp: tower glue cell h; pusher h-p and sticky h-s beside it at the same x (p, s orthogonal lateral units),
both fired in the tower's first rest slot (push, then pull the next slot); the plate's redstone block r = h-p-s
touches both pistons only at that slot (plate-tower offsets 0,1,2,1,1,1 from the fire slot).  TA is the rot180 image
of TB about the core line (+3 slots), so one plate RB powers all four pistons.
Plate (slot-4 frame): RB (0,0,0); pushed contacts (1,+-1,0) joined by (1,0,0); pulled contacts (-3,0,+-1) joined by
(-3,0,0); a 7-cell path round the piston lanes ((1,1,-1),(1,2,-1),(0..-3,2,-1),(-3,1,-1)), because glue next to a
piston lane drags the piston when the plate moves.
Ports: TA_in, TB_in prescribed (1 honey cell + 2 pistons each, caps 3); P_out natural.  Loads: plate 14 (no riders),
towers 3.  Why it matters: an engine body can host it with 1 extra cell + 2 riders; this clamp is what the banked
flyer bank/pl18/twin_screw_mmwmmw_tailplate.flyer uses (twin PL15 screws, rear host B11 + 1 stub cell).
'''),
    dict(id='n4_20', src='out_unitL', cells=44, load=22,
         key_shift=1, carriers=['T1_in', 'T4_in'], targets=['X_out', 'Y_out'], action='pull@1',
         rebuild='python run_unitL.py unitL_sol22.json out_unitL 22 --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)',
         notes='''# n4_20  Unit L: two SAME-class mmwmmw plates that pull each other - a two-body mmwmmw loop (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: unitL2.py (anchors + 2-fold tied routing with
tools/spacetime_route.py), unitL_sol22.json (the answer), run_unitL.py (export); unitL.py is the hand draft.
First extension in which two mmwmmw bodies drive each other (n4_16/17: P drives Q, never back).  Slot lemma (NOTES):
a plate resting at r, r+3 can push only class r-1 and pull class r-1 or its own class, so a mutual pair must be one
class.  X and Y both rest 0,3 (word wmmwmm):
  slot 1 / 4: hopper pulls - hX0 / hX3 ride X and pull Y, hY0 / hY3 ride Y and pull X (fired at the rest slots 0 / 3,
              so each plate is the last carrier of its own hoppers);
  slot 2 / 5: tower pulls - one sticky per plate on T1 (window 1,2, fired 1) and on T4 (window 4,5, fired 4).
At slot 3 / 0 both plates rest, so the towers carry the hoppers (T4 the f0 pair, T1 the f3 pair) and power them
(an f0 hopper sees a unique offset only against the window-4,5 tower: T4's RB; f3: T1's RB).  A tower that carries
a hopper at r+3 always touches the victim's pulled cell at r, so the towers are honey and both plates slime (X and Y
never touch).  2-fold symmetric: state(t+3) = R(state(t)) + 2x with R = rot180 about the x axis; X <-> Y, T4 <-> T1.
Ports: T1_in (mwwmmm), T4_in (mmmmww) prescribed (1 glue + 1 RB + 1 carry cell, 2 stickies each, caps 7);
X_out, Y_out natural.  Loads (checker): X, Y 19 cells + 2-3 riders = 21-22, towers 3 + 2-4; sim whole max action 20
(before_natural) / 22 (after_natural).  A mechanism proof, not a load record: as the back of a flyer each tower would
be an engine rear host taking 2 stickies + RB + carry cell.
'''),
    dict(id='n4_21', src='out_unitL4', cells=58, load=18,
         key_shift=1, carriers=['T1_in', 'T4_in', 'P1_in', 'P4_in'], targets=['X_out', 'Y_out'], action='pull@1',
         rebuild='ULSPEC="$(cat unitL4_spec18.json)" ULMAT4=S python run_unitL4.py unitL4_sol18.json out_unitL4 18 --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)',
         notes='''# n4_21  Unit L4: the same-class mmwmmw pair of n4_20 with the plates' power moved to two power towers   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates: unitL4.py (anchors + tied routing),
unitL4_spec18.json (anchors: hand-made 10-cell plate core), unitL4_sol18.json (routed cells), run_unitL4.py (export).
Mechanism as n4_20 (X, Y rest 0,3; hopper pulls at 1 / 4, tower pulls at 2 / 5; T4 / T1 carry and power the
hoppers), but the four tower stickies are fired by observers instead of plate RBs: P1 (word mwwmmm, like T1) moves
in slot 3, so it pulses at 4, 5, 0, 1 with offsets (P1 - T4) -2, -1, 0, 0 - unique at T4's fire slot 4; one observer
per sticky, facing it from y = +-2 (an observer facing T4's glue would sit beside that glue in slot 3 while T4
moves).  P4 (word mmmmww) is P1's image and fires T1's stickies.  The plates keep only their contacts and hopper
carriers: 15 cells instead of 19.  Doing it with observers on T1 / T4 themselves fails: each tower would have to
reach both stickies of the other and the two honey towers' arms cross (NOTES).
2-fold symmetric: state(t+3) = R(state(t)) + 2x, X <-> Y, T4 <-> T1, P4 <-> P1.  Materials: plates slime, T4 / T1
honey, P4 / P1 slime (they touch T4 / T1, never the plates).
Ports: T1_in, T4_in (caps 7), P1_in, P4_in (2 observers + 9 glue, caps 11) prescribed; X_out, Y_out natural.
Loads (checker): X, Y 15 cells + 1-3 riders = 16-18 (n4_20: 22); sim whole max action 16 (before_natural) /
18 (after_natural).
'''),
    dict(id='n4_22', src='out_unitA4', cells=18, load=4, S='mmwmmw+mwmmmw/mmwmwm',
         key_shift=1, carriers=['TA_in', 'TB_in'], targets=['P_out'], action='push@1',
         rebuild='python run_unitA4.py --samples  (run inside flyers/WIP/experiments/mmwmmw_ext_20261208/plates/)',
         notes='''# n4_22  Unit A4: Unit A (n4_15) with a 4-cell plate, endogenous load 4 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitA4.py (+ run_unitA4.py).  Same job as n4_15:
plate P (class 0, wmmwmm) moved by the push-then-pull clamps of towers TA (window 1,2) and TB (window 4,5).
The plate keeps only its two contacts, the core cell joining them and the pushers' RB (4 cells).
The stickies' RB and the two core glue cells are gone: with them, the core glue next to the sticky lanes made P
carry its own stickies (+1 rider).  Each sticky is powered instead by a prescribed power body (RB + one glue anchor).
- PA (wmwmmm) powers TA's sticky and PB (mmmwmw) powers TB's.
- Relative to the plate's contact, their RBs sit 3,3,2,3,3,3 ahead from the fire slot on, so they meet the sticky
  (3,2,1,2,2,2) only when it fires.
- Search over all 15 four-move words: no single word serves both stickies except the plate's own (a static RB), so
  the power needs two bodies.  Pulls take third-party power safely; pushes do not (third-party RB drag).
Ports: TA_in, TB_in prescribed (5-cell rods carrying the pistons, caps 8), PA_in, PB_in prescribed power (caps 2);
P_out natural.  Loads (checker): P 4 cells + 0 riders in every move, i.e. every endogenous push / pull moves 4 blocks
(n4_15: 7-8); towers 7, power bodies 2.
'''),
    dict(id='n4_23', src='../ringcell/out', cells=23, load=19, key_shift=0, partial=True,
         key='N4|C:mmwmmw|S:mmwmmw|push@0|T:mmwmmw', source='flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer',
         status='reference only (one body of the PL19 record ring)',
         carriers=[], targets=['S_out'], action='push@0',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/ringcell/build.py',
         notes='''# n4_23  Tight ring cell: one body of the PL19 push-then-pull mmwmmw ring (N4)   STATUS: PASS both orders, 80/80 each
Source: flyers/bank/pl19/push_pull_mmwmmw_tight6.flyer at tick 0 (bodytrack ids).  Builder: ringcell/build.py.
Subject B14 (mmwmmw, rests 2 and 5; 11 slime + 2 redstone blocks) is moved only by its own four pistons, all
powered by its own RBs: pusher B11 at slot 0 then sticky B29 pulls at 1; pusher B9 at 3 then sticky B27 pulls at 4.
Each pusher sits 1 behind the shared contact and its sticky 3 ahead of it in the same lane.
Prescribed (cap 1 single-piston rides), standing in for the removed neighbours:
- B14's four pistons ride its successor B17 at slots 2 and 5, while B14 rests;
- the predecessor's pistons are kept as passengers: B5, B23 (wmmmmw) ride the removed B12 at slot 2, and B7, B25
  (mmwwmm) at slot 5.  Their slot-3 move is left natural: B12 and B14 move together then, and whichever moves first
  takes them;
- B12's two RBs are kept as prescribed power inputs (word mwmmwm, cap 1), so the passengers fire and are frozen as
  in the ring.  Without them B7 is not frozen at slot 3 and B14 drags it.
Loads (checker): S's pushes 17, pulls 19: 13 cells + 2-6 riders.  The 6-rider pulls are why the ring needs PL19
(ptp/FLOOR.md).  Same job as n4_13 (pull-twice body, 20 cells, loads 18-20) with a 13-cell body.
'''),
    dict(id='n4_24', src='out_unitH', cells=23, load=13, key_shift=1, S='mmwmmw',
         carriers=['H1_in', 'H2_in'], targets=['P_out'], action='push@1',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitH.py --samples',
         notes='''# n4_24  Unit H: an mmwmmw plate driven with no mmmmww body (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitH.py (+ run_unitH.py).
Plate P (class 0, rests 0 and 3) has Unit A's lanes: in each lane a pusher sits 1 behind the contact and a sticky 3
ahead.  Lane A fires at 1, lane B at 4, all four powered by P's own two RBs.  The pistons are carried in two parts:
- by P itself at u3, u4: K ext 2 behind the contacts for the pushers, the core cell 2 ahead for the stickies;
- by a helper of the third four-move class at u2, u3 and u5.  H1 is mwmmmw (rests 1, 5) for lane A; H2 is mmwmwm
  (rests 2, 4), its 2-fold image, for lane B.
A helper meets each piston at two offsets (u2-u3 and u5), so it is a 6-cell honey rod beside the lane.  K ext is cut
off by the pushers' RB and hangs on a 3-cell bridge.
Why it matters: n4_15 / n4_22 need mmmmww towers (windows 1,2 and 4,5) to carry the pistons all the way.  Here the
plate carries them at u3-u4 itself, so the front only has to supply wmwmmm-class bodies.  That is the same split as a
ring body (owner + other carriers; ptp/FLOOR.md).
Ports: H1_in, H2_in prescribed (6-cell rods, caps 8); P_out natural.  Loads (checker): P 11 cells + 2 riders = 13 in
every move; helpers 6-8.  2-fold symmetric (+3 slots, y -> -y).
'''),
    dict(id='n4_25', src='out_unitH2', cells=24, load=10, key_shift=1, S='mmwmmw+wmmmwm/mwmwmm',
         carriers=['H1_in', 'H2_in'], targets=['P_out'], action='push@1',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/plates/run_unitH2.py --samples',
         notes='''# n4_25  Unit H2: Unit H with observer-powered pushers; no mmmmww body, every load <= 10 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/plates/unitH2.py (+ run_unitH2.py).  Same bodies and lanes as
n4_24, with one change: the pushers are fired by an observer on each helper instead of the plate's RB.
- H1 (mwmmmw) moves at 0, 2, 3, 4, so its observer pulses at 1, 3, 4, 5.  Its offset to the lane-A pusher is 0 only
  at slot 1, the fire slot.  One observer beside the lane (z = 1), facing the pusher and held by one honey cell,
  fires it then and only then.
- H2 (mmwmwm) does the same for lane B (2-fold image).
- The plate's K@-1 becomes glue, so K ext joins the core and n4_24's 3-cell bridge goes.  Plate: 2 contacts + 5 core
  glue + the stickies' RB = 8 cells.
Ports: H1_in, H2_in prescribed (6-cell rod + glue + observer, caps 10); P_out natural.
Loads (checker): plate 8 + 2 riders = 10 in every move; helpers 8-10.  2-fold symmetric.
Compare n4_15 (Unit A): plate 7-8 and towers 8, but its towers are mmmmww bodies.
'''),
    dict(id='n4_26', src='../hring/out_v1_15', cells=78, load=15,
         key='N4|C:wmwmmm/mmmwmw/wmmmwm/mmwmwm/mwmmmw|S:mmwmmw|push@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='push@0',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/build_v1.py && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_v1.py 15 --samples',
         notes='''# n4_26  PL19 ring relieved by helper carriers: six mmwmmw ring bodies at load 15 (N4)   STATUS: PASS both orders, 80/80 each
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
'''),
    dict(id='n4_39', src='../hring/out_pp12_17', cells=220, load=17,
         key='N4|C:wwmmmm/mmwwmm/mmmmww|S:mmwmmw|pull@0|T:mmwmmw*12|light28', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="(n4_37's rebuild up to s1t/s12norb.pkl) && cd flyers/WIP/experiments/mmwmmw_ext_20261208/tfront && rm -f powopts12.pkl && for s in X0Pb X0Qb X1Pb X1Qb X2Pb X2Qb; do python powopts12.py $s; done && python pick12.py ../s1t/pp12.pkl --nocarriers && PKL=../s1t/pp12.pkl python merge12.py ../s1t/pp12m.pkl --merge none && cd ../hring && python run_fs1.py 17 --pkl ../s1t/pp12m.pkl --tag pp12 --cap 18 --samples",
         notes='''# n4_39  n4_37 with a light front: per quarter one power body per tower word (4-7 cells) + n4_33's four 1-cell carriers (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/tfront/ (powopts12.py, pick12.py --nocarriers, merge12.py).
Ring: as n4_37 (rot90 12-ring, pad shed + relink + front RB dropped: 12 cells + <= 5 riders = 17).
Front, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), 28 bodies, 76 cells:
 power, per quarter one body per word, the two power cells of that word placed next to each other
 (pick12.py: every clean option per sticky, Manhattan MST per word):
 T2 (mmwwmm) S 4 cells: X1Qb observer (3,1,3) + X0Qb RB (4,0,2) + glue (4,1,2), (4,1,3);
 T0 (wwmmmm) S 4 cells: X2Pb observer (4,5,2) + X1Pb RB (5,3,2) + glue (5,4,2), (5,5,2);
 T4 (mmmmww) S 7 cells: X0Pb observer (2,-5,5) + X2Qb RB (4,-3,7) + 5 glue;
 carriers: n4_33's 16 one-cell bodies (mmwwmm (1,0,3), (1,2,4); wwmmmm (2,2,1) S, (2,4,2) H; and images).
Ports: the 28 front bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring 17; fails at 16 (push limit exceeded at tick 2).
Power bodies open to the front with their rot90 images (tfront/open12.py, PKL=../s1t/pp12m.pkl): 5, 4, 7 steps to x >= 9.
Why: slot level (tools/slot_closure.py --given/--base/--cap, NOTES 10:53) lets T0 T2 T4 close against this ring at
3 riders per front move if the ring takes front hoppers in its heavy slots (ring 18).  Power bodies of 4-7 cells
leave room for that (4-7 + 3 <= 10); merging the carriers in as well costs 13-16 cells (n4_38): the carriers leave
the ring face only by 7-9 cell routes.
Open: drives for these 28 bodies (the carriers are the hard part: 16 one-cell bodies, each needing its own push).
'''),
    dict(id='n4_38', src='../hring/out_m12c_17', cells=328, load=17,
         key='N4|C:wwmmmm/mmwwmm/mmmmww|S:mmwmmw|pull@0|T:mmwmmw*12|merged16', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="(n4_37's rebuild up to s12both.pkl) && cd flyers/WIP/experiments/mmwmmw_ext_20261208/tfront && python merge12.py ../s1t/m12c.pkl && cd ../hring && python run_fs1.py 17 --pkl ../s1t/m12c.pkl --tag m12c --cap 18 --samples",
         notes='''# n4_38  n4_37 with its 40 front bodies merged into 16: one body per tower word and material per quarter (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/tfront/merge12.py on n4_37's s1t/s12both.pkl.
Ring: as n4_37 (rot90 12-ring, pad shed + relink + front RB dropped: 12 cells + <= 5 riders = 17).
Front: per quarter four bodies, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey):
 T2 (mmwwmm) S, 13 cells: both Qb carriers + X0Qb RB + X1Qb observer, joined by 7 glue cells;
 T0 (wwmmmm) S, 16 cells: X0Pb carrier + X1Pb RB + X2Pb observer, joined by 11 glue cells;
 T0 H, 1 cell: X1Pb carrier;  T4 (mmmmww) S, 16 cells: X0Pb observer + X2Qb RB, joined by 12 glue cells.
Joins are A* glue paths with their rot90 images that add no checker error and keep off every ring piston.
Two simulator facts the checker lacks (tools/spacetime_trace.py): only glue sticks, so a path that reaches a
body's RB joins nothing (the RB is pushed along, the glue behind it stays); and glue next to a ring piston sticks to it.
Ports: the 16 front bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring 17; fails at 16 (push limit exceeded at tick 2).
All four quarter bodies are open to the front with their rot90 images (tfront/open12.py, PKL=../s1t/m12c.pkl):
7-9 glue steps from their first glue cell to x >= 9.
Open: one body per word and material (6 bodies): the T2 quarters join through the front (stalks to x >= 8,
--full --via 8), the T4 quarters did not within 5 s; and a drive for these bodies.
'''),
    dict(id='n4_37', src='../hring/out_both12_17', cells=208, load=17,
         key='N4|C:wwmmmm/mmwwmm/mmmmww|S:mmwmmw|pull@0|T:mmwmmw*12', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase12.py && python norb12.py && RING=relbase12_norb.pkl python sym12.py s12norb.pkl && cd ../tfront && RING=../s1t/s12norb.pkl python pow12sym.py ../s1t/s12both.pkl --words T0,T2,T4 && cd ../hring && python run_fs1.py 17 --pkl ../s1t/s12both.pkl --tag both12 --cap 18 --samples",
         notes='''# n4_37  The PL19 12-ring at ring load 17: both ways to reach 18 at once, with a front of even tower words only (wwmmmm, mmwwmm, mmmmww) (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relbase12.py, norb12.py, sym12.py) + tfront/pow12sym.py, hring/run_fs1.py.
Ring: the rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer.  Each body sheds one front pad and relinks with one
cell (relbase12, n4_33) AND drops its front redstone block (n4_35): 12 cells + <= 5 riders = 17.
Front, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), only the three even tower words of mixed_screw_pl15:
 carriers, 16 one-cell bodies: mmwwmm (T2) S at (1,0,3) and (1,2,4) (Qb carries @0, @1), wwmmmm (T0) S at (2,2,1)
 and H at (2,4,2) (Pb carries @3, @4), and images;
 power, 24 two-cell bodies (power cell + glue): X0Pb T4 observer, X0Qb T2 RB, X1Pb T0 RB, X1Qb T2 observer,
 X2Pb T0 observer, X2Qb T4 RB, and images.
Ports: the 40 front bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 17; fails at 16 (push limit exceeded at tick 2).
Every front body is open to the front with its rot90 images (tfront/open12.py; PKL=../s1t/s12both.pkl):
carriers 7-9 glue steps to x >= 9, power bodies 3-6.
Open: a front engine of T0 / T2 / T4 bodies carrying these 40 cells (the word set of mixed_screw_pl15, whose rot180
centre does not match the ring's rot90 centre).  Ring load 17 leaves the front 2 rider slots of slack below 19.
'''),
    dict(id='n4_36', src='../hring/out_hyb6b_18', cells=90, load=18,
         key='N4|C:mwwmmm/mmmwwm/wmmmmw|S:mmwmmw|pull@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && DROP=X0 python hyb6.py hyb6b.pkl && cd ../hring && python run_fs1.py 18 --pkl ../s1t/hyb6b.pkl --tag hyb6b --cap 18 --samples",
         notes='''# n4_36  PL19 6-ring at load 18 with a front of one tower parity only (mwwmmm, mmmwwm, wmmmmw) (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/hyb6.py (DROP=X0), hring/run_fs1.py.
Why: on the 6-ring (the only ring type whose symmetry centre can match mixed_screw_pl15's) neither tower parity can
power every sticky (even: all but X0Pb; odd: all but X2Qb; tfront/pow2_env.py).  So mix the two ways to reach 18:
X0 / X3 drop their front RB (12 cells + 6 riders), X1, X2, X4, X5 shed a front pad and relink with one cell
(relbase.py a: 13 cells + 5 riders).  Every remaining duty then takes odd towers:
X0Qb carry @0 mwwmmm H (1,-1,2); X1Qb carry @1 mmmwwm S (1,1,3); X0Pb carry @3 (and X1Pb @4) mwwmmm S (2,2,1);
X0Pb power: wmmmmw S RB (4,1,1) + glue; X0Qb power: mwwmmm S observer (3,-1,2) + glue; each with its 2-fold image
((x,y,z) -> (x,5-y,2-z), slime <-> honey): 10 front bodies, 14 cells.
Ports: the front bodies are prescribed inputs (caps 18); the six ring bodies are natural outputs.
Loads: ring 18; fails at 17 (push limit exceeded at tick 2).
Open: the X0Pb carrier cell (2,2,1) is enclosed (s1t/open6.py: no free path; the same cell as n4_32's), so this
front cannot be joined to an engine as built.  The other variant (DROP=X0,X1: X1 drops its RB too) has a clash
between X1Pb's only carrier (mwwmmm H) and its only power bodies (wmmmmw observer); relbase.py b's X2 shed leaves
X2Qb uncarriable.  The other front bodies are open (3-9 steps to x >= 8).
'''),
    dict(id='n4_35', src='../hring/out_pow12_18', cells=192, load=18,
         key='N4|C:wwmmmm/mmwwmm/mmmmww|S:mmwmmw|power@0|T:mmwmmw*12', key_shift=0,
         carriers=[], targets=[], action='power@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/tfront && python pow12sym.py pow12.pkl && cd ../hring && python run_fs1.py 18 --pkl ../tfront/pow12.pkl --tag pow12 --cap 18 --samples",
         notes='''# n4_35  n4_27's change on the rot90 12-ring: twelve mmwmmw ring bodies at load 18, 24 stickies powered by three even tower words (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/tfront/pow12sym.py (hring/run_fs1.py).
Ring: the banked rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer with its 12 front redstone blocks removed
(12 cells + <= 6 riders = 18; every carrier and pad kept).
Front: 24 two-cell bodies (power cell + one glue cell), rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey):
X0Pb T4 (mmmmww) observer, X0Qb T2 (mmwwmm) RB, X1Pb T0 (wwmmmm) RB, X1Qb T2 observer, X2Pb T0
observer, X2Qb T4 RB, and their images.  Only three words, all towers of one parity: the word set of
mixed_screw_pl15.  (On the 6-ring, n4_30 / n4_31, X0Pb needed T5.)
Ports: the 24 power bodies are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18; fails at 17 (push limit exceeded at tick 2).
Every power body is open to the front: 3-6 glue steps to x >= 9 with its rot90 images (tfront/open12.py).
Open: a front engine of T0 / T2 / T4 bodies carrying these power cells.  mixed_screw_pl15 has exactly these words,
but its rot180 centre and the ring's differ by half a block in z, so no common symmetric placement exists.
'''),
    dict(id='n4_34', src='../hring/out_sym12odd_18', cells=172, load=18,
         key='N4|C:mwwmmm/mmmwwm|S:mmwmmw|pull@0|T:mmwmmw*12', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase12.py && python sym12.py s12odd.pkl --words mwwmmm,mmmwwm,wmmmmw && cd ../hring && python run_fs1.py 18 --pkl ../s1t/s12odd.pkl --tag sym12odd --cap 18 --samples",
         notes='''# n4_34  n4_33 with the other tower phase: the PL19 12-ring at load 18 with sixteen 1-cell front carriers of mwwmmm / mmmwwm (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relbase12.py, carry1.py --words T1,T3,T5, sym12.py).
Ring: as n4_33 (the rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer, one shed + one relink cell per body:
13 cells, both RBs, all 48 pistons, worst 5 riders; 24 single-slot sticky carries left open).
Front: 16 one-cell bodies, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), two odd tower words:
mmmwwm (T3) at (1,0,3) S and (1,2,4) S and images (Qb carries), mwwmmm (T1) at (2,2,1) S and (2,4,2) H and images
(Pb carries).  Tower parity is relative to the engine's start phase (an engine started one slot later has the other
parity), so n4_33 and n4_34 are two phase choices of the same interface, at different cells.
Ports: the 16 front cells are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 13 + <= 5 riders = 18; fails at 17 (push limit exceeded at tick 2).
Why: a second set of carrier cells for the same engines.  slot_closure T1 T3 T5 alone does not close (T1@5, T3@1, T5@3 have no option), but with the ring words
M0 M1 M2 added it closes at 4 riders per move, ring bodies carrying the hoppers of those three moves.  So odd towers plus the
ring is the slot-level closure the 12-09 ruling wants (front and ring carry each other; no complete tower engine).
Open: the front itself.  One body per word and material would need 4 fingers spread over an 8 x 10 patch of the ring face
(about 20 glue cells), so the front must be many light bodies.
'''),
    dict(id='n4_33', src='../hring/out_sym12_18', cells=172, load=18,
         key='N4|C:wwmmmm/mmwwmm|S:mmwmmw|pull@0|T:mmwmmw*12', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase12.py && python sym12.py s12.pkl && cd ../hring && python run_fs1.py 18 --pkl ../s1t/s12.pkl --tag sym12 --cap 18 --samples",
         notes='''# n4_33  PL19 12-ring that keeps both RBs, at load 18: sixteen 1-cell front carriers of two even tower words (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relink_env.py, relbase12.py, sym12.py, encl_env.py).
Start: the banked rot90 12-ring bank/pl19/push_pull_mmwmmw_tight12.flyer (13 cells = 11 glue + 2 RBs, <= 6 riders).
As n4_32 on the 6-ring: each body sheds one front cell that rides in both of its 6-rider slots and gets one relink
cell (class 0 bodies their own sticky carrier, classes 1 and 2 the S1 sticky pad): 13 cells, both RBs, all 48
pistons, worst 5 riders.  24 single-slot sticky carries are left open (u2 / u3).
Front: 16 one-cell bodies, rot90 symmetric ((x,y,z) -> (x,z-5,6-y), slime <-> honey), only two words:
mmwwmm at (1,0,3) and (1,2,4) and images (Qb carries), wwmmmm at (2,2,1) and (2,4,2) and images (Pb carries).
Unlike n4_32 every carrier cell is open to the front: straight glue paths reach x = 9 (s1t/encl_env.py).
Ports: the 16 front cells are prescribed inputs (caps 18); the twelve ring bodies are natural outputs.
Loads: ring bodies 13 + <= 5 riders = 18; fails at 17 (push limit exceeded at tick 2).
Why: the interface for an even-tower front engine (the cheap 3.333 engines, mixed_screw PL15, are even towers).
Open: such an engine with T0 / T2 bodies reaching these 16 cells.  mixed_screw_pl15 as is does not: its nearest
right-word glue is 3-8 cells away at the closest clean offset (tfront/gap_rel.py), and even towers do not close
in the slot model (mixed_screw is self-timed).
'''),
    dict(id='n4_32', src='../hring/out_rel_a_18', cells=84, load=18,
         key='N4|C:mwmmmw/mmwmwm|S:mmwmmw|pull@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='pull@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/s1t && python relbase.py a && python relhelp.py && cd ../hring && python run_fs1.py 18 --pkl ../s1t/rel_a.pkl --tag rel_a --cap 18 --samples",
         notes='''# n4_32  PL19 ring that keeps both RBs, at load 18: four 1-2 cell front carriers of two words (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/s1t/ (relink.py, relbase.py, carry1.py --pkl, one.py, relhelp.py).
Start: the banked PL19 ring bank/pl19/push_pull_mmwmmw_tight6.flyer (13 cells = 11 glue + 2 RBs, up to 6 riders).
Each ring body sheds one front pad cell whose riders sit in both of its 6-rider slots, and gets one new glue cell
that relinks the part the pad held (s1t/relink.py; the pads alone are structural): still 13 cells, both RBs and
all 24 pistons kept, worst 5 riders.  X1 / X4 shed the S1 sticky pad (1,1,2) / (1,4,0), relinked by (1,2,2) /
(1,3,0); X2 / X5 (1,3,3) / (1,2,-1), relinked by (1,4,3) / (1,1,-1); X0 / X3 shed their own sticky carrier (2,0,1) /
(2,5,1), relinked by (1,0,0) / (1,5,2).  12 single-slot sticky carries are left open (u2 / u3 only):
X0Pb and X3Pb at slots 3, 4, X1Pb / X4Pb at 4, X0Qb / X3Qb at 0, 1, X1Qb / X4Qb at 1.
Front: mwmmmw one cell (1,2,1) slime / (1,3,1) honey carries X0Pb u2-u3 and X4Pb u2 (image: X3Pb, X1Pb);
mmwmwm two cells (1,-1,2) + (1,1,3) slime / images honey carry X0Qb u2-u3 and X1Qb u2.  No front power: the ring
powers itself as in PL19.  2-fold symmetric (x, 5-y, 2-z).
Ports: the front cells are prescribed inputs (6 pieces, caps 18, model loads 3-4); the six ring bodies are natural outputs.
Loads: ring bodies 13 + <= 5 riders = 18; fails at 17 (push limit exceeded at tick 2).
Compare n4_27 (front RBs moved to 12 front bodies) and n4_26 (helpers carry pushers, ring 11 cells, load 15).
Open: a closed flyer needs the two front words driven.  With exact single-cell carriers (tools/contact_plans.py
--cap) the ring's spare never helps and the front needs four words (K4, rider floor 5), as for n4_27.
And the X0Pb / X3Pb carriers are enclosed: every cell that carries X0Pb at slot 4 ((1,2,1) or (2,2,1), any word)
has no free neighbour beyond one more cell (s1t/encl.py), so no connected front body can hold it.  As built, n4_32
cannot be closed; another X0 / X3 shed would be needed, and their other sheds do not relink.
'''),
    dict(id='n4_31', src='../hring/out_pow4_18', cells=122, load=18,
         key='N4|C:wwmmmm/mmwwmm/mmmmww/wmmmmw|S:mmwmmw|power@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='power@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/pow4 && python pick4.py --opts && python enum4.py --force X1Pb:6 --max 3 --save 0 pick4b.pkl && for B in F_T0S F_T2S; do for i in 0 1; do python ../../../../../tools/spacetime_join.py free pick4b.pkl $B --part $i 2 --tie tie4:tie; done; done && python ../../../../../tools/spacetime_join.py join pick4b.pkl --order F_T0S,F_T2S --tie tie4:tie --out join4b.pkl && cp join4b.pkl ../hring/pow4_join4b.pkl && cd ../hring && python run_fs1.py 18 --pkl pow4_join4b.pkl --tag pow4 --cap 18 --samples",
         notes='''# n4_31  n4_27 powered by eight front bodies of four tower words: six mmwmmw ring bodies at load 18 (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/pow4/ (pick4.py, enum4.py, tools/spacetime_join.py, hring/run_fs1.py).
Same ring as n4_27 / n4_30: the PL19 ring without its six front RBs (12 cells per body, every carrier and pad kept).
n4_30 powers the 12 stickies from twelve 2-cell bodies of all six tower words.  Here only four words are used:
X0Pb/X3Pb wmmmmw (RB, the only tower word that fits), X0Qb/X3Qb mmwwmm (RB), X1Pb/X4Pb wwmmmm (RB),
X1Qb/X4Qb mmwwmm (observer), X2Pb/X5Pb wwmmmm (observer), X2Qb/X5Qb mmmmww (RB).  Power cells of the same word and
material share one body, so the front is 8 bodies (each word twice, slime / honey, 2-fold images):
wwmmmm 15 cells (powers 2 stickies, joined by an 11-cell glue path), mmwwmm 6 (2 stickies), mmmmww 2, wmmmmw 2.
Picked by backtracking over every checker-clean (RB or observer, glue side, material) option per sticky pair; the
wwmmmm pieces are joined over precomputed free cells (tools/spacetime_join.py).
Ports: the 8 front bodies are prescribed inputs (caps 18); the six ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18; fails at 17 (push limit exceeded at tick 2).
Why: fewer words and bodies to drive.  At slot level (tools/slot_closure.py) the four words do not close alone
(wwmmmm@4, mmmmww@2, wmmmmw@2, wmmmmw@4 have no option); with one more word, mwmwmm, they close with rider floor 5
(all six tower words close with floor 4 but need 12 bodies).  The ring cannot carry the missing hoppers: they ride
it only in its 18-load slots.
Open: a closed flyer needs an engine of these 8 bodies + a mwmwmm pair with loads <= 18.
'''),
    dict(id='n4_30', src='../hring/out_fst_18', cells=96, load=18,
         key='N4|C:mmmmww/mmmwwm/mmwwmm/mwwmmm/wwmmmm/wmmmmw|S:mmwmmw|power@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='power@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python frontsingle_t.py x --opts 0 && python frontsingle_t.py x --opts 1 && python frontsingle_t.py fs_t.pkl && python run_fs1.py 18 --pkl fs_t.pkl --tag fst --samples",
         notes='''# n4_30  n4_27 with tower-word power bodies: six mmwmmw ring bodies at load 18, stickies powered by mmmmww-class front bodies (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontsingle_t.py (+ run_fs1.py).
Same ring as n4_27: the PL19 ring without its six front RBs (12 cells per body, every carrier and pad kept).
Twelve 2-cell front bodies (an RB beside one sticky's base side at its fire slot + one glue cell) power the 12
stickies.  Unlike n4_27 they are all tower words (mmmmww class), one word per 2-fold sticky pair:
X0Pb/X3Pb wmmmmw, X1Pb/X4Pb wwmmmm, X2Qb/X5Qb mmmmww, X0Qb/X3Qb mmwwmm, X1Qb/X4Qb mmmwwm, X2Pb/X5Pb mwwmmm.
The positions are 2-fold symmetric (found by backtracking over every checker-clean option per sticky; a greedy
choice fails because the X1Pb and X2Qb power blocks interfere).
Ports: the 12 front bodies are prescribed inputs (caps 4); the six ring bodies are natural outputs.
Loads: ring bodies 12 + <= 6 riders = 18; fails at 17 (0/80, movement failure at tick 2).
Why: tower bodies are the only ones that carry a piston alone, so this is the interface a tower front engine would
drive.  It needs all six tower words, each twice, whereas every 3.333 engine we have uses even windows only
(NOTES 12-10 05:09-05:22).
Open: a closed flyer needs a tower engine whose rear bodies hold these 12 RBs at load <= 18.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python frontsingle_t.py x --opts 0 && python frontsingle_t.py x --opts 1 && python frontsingle_t.py fs_t.pkl && python run_fs1.py 18 --pkl fs_t.pkl --tag fst --samples
'''),
    dict(id='n4_29', src='../hring/out_fs3n_10', cells=88, load=10,
         key='N4|C:wmwmmm/mmmwmw/mmwmwm/mwmwmm/wmmmwm/mwmmmw/wmmwmm|S:mmwmmw|carry+power@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='power@0',
         rebuild="cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python build_v1.py && python frontstrip2.py fs3n.pkl --base v1_s3.pkl --keep 'X3:3,5,2' --detach --noring && python run_fs1.py 10 --pkl fs3n.pkl --tag fs3n --cap 6 --samples",
         notes='''# n4_29  PL10 ring: n4_26 (rear helpers) + n4_28 (front cut), mmwmmw ring bodies of 7-8 cells (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/build_v1.py + frontstrip2.py (+ run_fs1.py).
Start: n4_26 (hring/build_v1.py -> v1_s3.pkl): the PL19 ring with each body's K ext and S1 pusher pad removed and
eleven helpers of the wmwmmm class carrying the pushers at u2-u4 (ring 11 cells, load 15).
Then the n4_28 cut on top (hring/frontstrip2.py --base v1_s3.pkl): every ring body also loses all cells at x >= 2,
and 2-fold symmetric front bodies carry the 12 stickies at u2-u5 and power them.  As in n4_28, X2Qb / X5Qb at u5
is carried by a 1-cell body of the ring word wmmwmm (k_X3 / k_X0; no other word fits); no other helper has a
ring-class word (--noring), none is of the mmmmww class.
Ring: 7 cells (X0, X3) or 8 (the others), rear RB and all 24 pistons kept.  Helpers: 25 bodies, 41 connected
pieces (42 cells), all prescribed inputs (cap 6: in before_natural order h_X0Pa moves first and takes 6 blocks;
after_natural max 4); the six ring bodies are natural outputs.
Loads: ring bodies 7-8 + <= 2 riders = 10 (sim whole max action 10 both orders; fails at push limit 9).
Compare n4_28 (14), n4_26 (15), n4_27 (18) and the closed PL19 ring.
Open: a closed flyer needs the 41 helper pieces driven, behind and in front of the ring.
Rebuild: cd flyers/WIP/experiments/mmwmmw_ext_20261208/hring && python build_v1.py && python frontstrip2.py fs3n.pkl --base v1_s3.pkl --keep 'X3:3,5,2' --detach --noring && python run_fs1.py 10 --pkl fs3n.pkl --tag fs3n --cap 6 --samples
'''),
    dict(id='n4_28', src='../hring/out_fs2k_14', cells=88, load=14,
         key='N4|C:mmmwmw/mmwmwm/mwmwmm/wmmmwm/mwmmmw/wmmwmm|S:mmwmmw|carry+power@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='power@0',
         rebuild="python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontstrip2.py fs2.pkl --keep 'X3:3,5,2' --detach && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_fs1.py 14 --pkl fs2.pkl --tag fs2k --samples",
         notes='''# n4_28  PL14 ring: six mmwmmw ring bodies cut to their rear half (9-10 cells), all front duties on prescribed front bodies (N4)   STATUS: PASS both orders, 80/80 each
Own design, flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontstrip2.py (+ run_fs1.py).
Start: the banked PL19 ring bank/pl19/push_pull_mmwmmw_tight6.flyer (13 cells per body, up to 6 riders).
Every ring body loses all its cells at x >= 2 (its own sticky carrier K@+2, the successor's sticky pads S1, S2 and
its front RB): 9 cells (X0, X3, which had 4 such cells) or 10 cells (the others had 3), rear RB kept.
The ring keeps all 24 pistons and their fire slots.  The 12 stickies lose their carriers at u2..u5 and their power.
Front bodies take both duties, 2-fold symmetric (X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z), slime <-> honey):
per sticky a 1-cell body of word rot(wmwmmm) where it fits, then single cells on helpers or new 1-cell bodies for
the slots still missing, then RBs on helpers for power.  One slot (X2Qb / X5Qb at u5) has only one free carrier,
the ring cell X3 (3,5,2) / X0 (3,0,0), which cannot stay on the ring (it is cut off from the rest of the body);
it is a 1-cell front body k_X3 / k_X0 of the ring's own word wmmwmm (no other word fits there).
Front words: mmmwmw x2, mmwmwm x4, mwmwmm x2, wmmmwm x2, mwmmmw x2, wmmwmm x2 (no mmmmww class).
Ports: the front bodies split into 30 connected pieces (lone RBs are their own pieces; 30 cells), all prescribed
inputs (caps 4); the six ring bodies are natural outputs.
Loads: ring bodies 9-10 + <= 4 riders = 14 (sim passes at push limit 14, fails at 13: push limit exceeded).
Compare n4_27 (ring 12 cells, load 18) and the closed PL19 ring.
Open: a closed flyer needs the 30 front pieces driven (a front engine; the front is empty here).
Rebuild: python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontstrip2.py fs2.pkl --keep 'X3:3,5,2' --detach && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_fs1.py 14 --pkl fs2.pkl --tag fs2k --samples
'''),
    dict(id='n4_27', src='../hring/out_fs1_18', cells=96, load=18,
         key='N4|C:wmwmmm/mmmwmw/mwmmmw/wmmmwm|S:mmwmmw|power@0|T:mmwmmw*6', key_shift=0,
         carriers=[], targets=[], action='power@0',
         rebuild='python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/frontsingle.py fs1.pkl && python flyers/WIP/experiments/mmwmmw_ext_20261208/hring/run_fs1.py 18 --samples',
         notes='''# n4_27  PL19 ring with no front redstone: six mmwmmw ring bodies at load 18, stickies powered from the front (N4)   STATUS: PASS both orders, 80/80 each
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
'''),]

def main():
    import sys
    only = set(sys.argv[1:])
    ix = json.loads((BANK / 'index.json').read_text())
    ids = {e['id'] for e in ix['entries']}
    for E in ENTRIES:
        if only and E['id'] not in only: continue
        src = HERE / E['src'] if not E['src'].startswith('../') else (HERE / E['src']).resolve(); dst = BANK / 'n4' / E['id']
        dst.mkdir(parents=True, exist_ok=True)
        for f in ['candidate.flyer', 'drive.txt', 'before_natural.json', 'after_natural.json']:
            shutil.copy(src / f, dst / f)
        (dst / 'NOTES.md').write_text(E['notes'] + f'Rebuild: {E["rebuild"]}\n')
        c = json.loads((src / 'before_natural.json').read_text())
        drive = [list(map(int, l.split())) for l in (src / 'drive.txt').read_text().splitlines() if l.strip()]
        ports = []
        k = E['key_shift']
        for p in c['ports']:
            q = dict(name=p['name'], role=p['role'], word=p['word'], at=p['at'])
            if p['role'] == 'input':
                # per-slot caps of this port: drive lines at the port's own cell (x follows the port's word)
                caps = [None] * 6
                for ln in drive:
                    s, cyc = (ln[0] // 2) % 6, ln[0] // 12
                    x = p['at'][0] + 4 * cyc + p['word'][:s].count('m')
                    if (ln[1], ln[2], ln[3]) == (x, p['at'][1], p['at'][2]):
                        caps[s] = ln[4]
                if E.get('partial'):   # some input slots are natural (the fixture's own pieces move the port)
                    assert all(c is None or ch == 'm' for c, ch in zip(caps, p['word'])), (E['id'], p['name'], caps)
                else:
                    assert [c is not None for c in caps] == [ch == 'm' for ch in p['word']], (E['id'], p['name'], caps)
                q['caps'] = caps
            ports.append(q)
        wd = {p['name']: p['word'] for p in c['ports']}
        key = E['key'] if 'key' in E else 'N4|C:' + '/'.join(rot(wd[n], k) for n in E['carriers']) + '|S:' + E.get('S', 'mmwmmw') + '|' + \
              E['action'].split('@')[0] + '@' + str((int(E['action'].split('@')[1]) - k) % 6) + '|T:' + \
              '+'.join(rot(wd[n], k) for n in E['targets'])
        ent = dict(id=E['id'], family='N4', period_ticks=12, advance=4, bps=3.333, key=key,
                   source_flyer=E.get('source'), cells=E['cells'], recurrence='exact', boundary_envelope=None, ports=ports,
                   prescribed_strokes_per_period=sum(1 for l in drive if l[0] < 12),
                   reference=dict(endogenous_max_load=E['load'],
                                  orders_80_samples=dict(before_natural=True, after_natural=True)),
                   best=dict(status=E.get('status', 'own design (mmwmmw extension work 2026-12-08)')),
                   path=f'flyers/extension_bank/n4/{E["id"]}', note='hand-built with tools/spacetime.py')
        ix['entries'] = [e for e in ix['entries'] if e['id'] != E['id']] + [ent]
        print(E['id'], key)
    open(BANK / 'index.json', 'w', newline='\n').write(json.dumps(ix, indent=2) + '\n')

if __name__ == '__main__': main()
