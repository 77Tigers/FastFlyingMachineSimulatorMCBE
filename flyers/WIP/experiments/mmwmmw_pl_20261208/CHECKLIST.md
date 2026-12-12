# mmwmmw back loop, 3.333 bps, minimise PL (session 2026-12-08, deadline 18:39; part 3 deadline 2026-12-09 23:59)

Goal (user): lowest push limit for a working 3.333 bps flyer whose back loop is mmwmmw (rotations); front free;
size irrelevant; symmetric if possible. Start record: bank/pl22/pull_twice_mmwmmw.flyer (PL22).

- [x] read prior work (mmwpull PL22, hill_climb_3p333 PL15 mmmmww, nk stack) - 10:22
- [x] architecture: towers (V mmwmmw back body + F front host with 2-rest window); F clamps V (rigid push + rigid
      pull, powered by an RB on V: user's power trick); V's other run = own hoppers Qa (RB) + Qb (own observer);
      F moves by a random 4-hopper column around its RB, carried by V in F's window; V's hoppers carried by other bodies
- [x] tools/spacetime.py (space-time checker + flyer export), route.py (CP-SAT glue/power router)
- [~] single tower (V + F, 2 bodies): router UNKNOWN in 20 min; geometrically awkward -> parked - 10:45
- [x] all-hopper ring (every body mmwmmw, pushed by its own 4 hoppers; pure back loop) chosen instead - 10:45
- [x] first routed 2-ring failed in sim: model assumed simultaneous pushes. Sim pushes one at a time and moved blocks
      are immovable for the rest of the tick -> new rules (no entering another moving group's cell; a piston is
      movable until it fires, so no foreign moving glue on it in its fire slot). Checker + router fixed - 10:45
- [x] route2.py: lanes chosen by CP-SAT (optional pistons), assumption tags -> infeasible cores - 10:45
- [x] 2-ring proven impossible (core): a piston firing at f carried at f-1 by a body that also moves at f still
      touches it at f. Pa/Qa of class r need class r+1 carriers -> needs all 3 classes - 10:45
- [x] free-lane 3-ring: CP-SAT UNKNOWN (15 min); fixed-lane routing is fast, so lanes are now designed by hand - 11:34
- [x] carrier plan v2 (NOTES): C glue lateral at C-local -2, E glue lateral -3 or behind -4, own contact carries
      Pb at s1 / Qb at s4 -> exactly 4 riders per push, load = cells + 4 - 11:34
- [x] diagonal-lane 6-ring (ring6d): L<=21 proved infeasible; floor 18 even without connectivity - 11:34
- [x] plus-lane 6-ring (ring6plus / ring6m modules, own observer hard-powers glue H for Pb+Qb): no-connect floor 17,
      with connectivity L<=24 proved infeasible (lazy cuts) -> all-hopper bodies cost >= 21 cells; abandoned - 13:32
- [x] lazy connectivity (route2 without flow + component / root-boundary cuts): seconds per iteration - 13:32
- [x] route2 handles stickies (pull roles); tools/flyer_to_spacetime.py imports a flyer: PL22 record imports with
      0 checker errors and load 22 (model validated); re-routed with its pistons + sources -> flies at PL22 - 13:32
- [x] PL22 pistons, free glue + sources, L<=21: lazy cuts never connect (48 cells, 46 iters), flow model UNKNOWN - 14:15
- [x] rider analysis: pull-twice forces 5 riders (victim touches its sticky); push-then-pull lifecycle gives 4 riders, no-connect floor L16 (layouts.pp3) - 14:37
- [x] pp3 / re-timed PL22 lanes (layouts.pp_from): no-connect floor L15-16, but flow model UNKNOWN and lazy cuts
      climb to L21-22 without connecting; annealer (anneal.py: glue/source SA on the checker, soft connectivity,
      path moves) stalls at 6-10 errors - 16:17
- [x] pp6fix: symmetric 6-ring, hand-fixed diagonal lane pairs: nocon L16; flow / distance labels UNKNOWN even at
      L30; one body alone connects, two do not (incr.py) - 17:40
- [x] annealer chain on re-timed PL22 lanes: 0 rule errors, 2 stray components, but 20-22-cell bodies (load 27) - 18:15
- [x] hand-built push-then-pull module + sim check: Unit A (n4_15), PASS 80/80 - 2026-12-08 23:30
- [x] 6-tower symmetric ring: dropped (towers are mmmmww engines; user verdict 12-09 09:06) - 12-09 14:15
- [x] symmetric 6-ring (rot180) and 12-ring (rot90) of the PL22 record's own bodies, A<->C link re-closed onto the
      next segment (ring6p/rec6, rip6, ringk): checker-clean, 80/80 at PL22, fail at PL21; banked
      pl22/pull_twice_mmwmmw_ring6 + _ring12 - 12-09 10:15
- [x] PL20: tight push-then-pull 12-ring with touching lanes, 13/14/14, 80/80, banked pl20/push_pull_mmwmmw_tight12 - 12-09 14:48
- [x] PL19: tight ring XS sweep (best 13/14/13), MAXLOAD 19 rips (full / free core), scratch routing, relief by
      pred-pred / towers, RB on S, E+C lattice: all fail with a FIXED core column (14 + 6) - 12-09 15:15
- [x] **PL19**: free core glue (CORE=rb) + MAXLOAD 19 rips -> every body 13 + 6; 6-ring and 12-ring 80/80, banked
      pl19/push_pull_mmwmmw_tight6 + tight12 - 12-09 15:31
- [x] PL18: all 216 distinct tight 6-rings x 2 XS (free-core MAXLOAD 18), E-role candidates (EREG), 12-ring single
      types, hand count (10 elements + K@0 + 2 joins = 13, 6 riders): no PL18 - 12-09 18:05
- [x] push-then-pull closed mmwmmw ring (rider floor 4): rot90 12-ring of chain lane pairs, routed by flow + coordinate
      descent (ptp/), sim 80/80 at PL22, banked pl22/push_pull_mmwmmw_ring12 - 12-09 10:55
- [x] push-then-pull ring at PL21: corners 16 + 6 riders; contact offsets (XS), no self-carry (NOSELF), 200 layouts
      (all share the corner shape), free core glue, load cap 21 (rip12m MAXLOAD): all fail; tight closure is
      impossible for rot90 / rot180 / mirror rings (chainL.py, chainM.py); a pred-S column cell touches both pred
      lanes, so S-carry bodies always take 6 riders - 12-09 11:25
- [x] split-lane carry ring (split/): 215 rot180 layouts, unconnected 12 / load 18 like the chain, connected UNKNOWN;
      corner trim to 15 / load 19 moves 2 runs to X10 -> 24 - 12-09 14:15
- [x] 80/80 bank check of the record, bank, update RESEARCH_LOG + INDEX (rings banked + catalogued, log updated) - 12-09 14:45
- [x] twin engines (PL15 screw + rot180 copy 3 slots later) give odd windows; flies at PL15 - 12-09 03:00
- [x] twin + Unit A on front host B86: 80/80 at PL19 (plate at the front) - 12-09 04:10
- [x] twin + square clamp (1-cell stub on B11) + plate tail: plate is the rearmost body, 80/80 at PL18, banked
      flyers/bank/pl18/twin_screw_mmwmmw_tailplate.flyer - 12-09 04:16
- [x] PL17: split clamps, stub-free, mid hosts, front pushers, all-pull, moved riders - all fail; PL18 forced on
      PL15 twins (15 + stub + 2 pistons) - 12-09 05:32 (ext NOTES)
- [x] n4_21 Unit L4 (load 18, was 22), tools/slot_closure.py (rider floor 4) - 12-09 05:52
- [x] strict 3-plate push-then-pull ring, diagonal split lanes (ring3s/): unconnected 12 cells / load 16, connected
      UNKNOWN in 5 s, greedy joins 54-66; PL22 record re-timed needs 18 cells - 12-09 06:15
- [x] user: PL18 twin = mmmmww engines towing a plate, does NOT count; strict record stays PL22 - 12-09 09:06
- [x] cross core (cross.py): 9-cell plate (spine 3 + 4 contacts + 2 RBs), clean alone for all classes - 12-09 09:08
- [x] 6-ring of cross plates (r6.py, 2-fold): unconnected 17 cells + 5 riders = 22 -> dead - 12-09 09:12
- [x] braid ring with split plates (13-cell core, link tables, 6-ring + octahedral): unconnected load 21, pads
      2-7 cells from their bodies -> estimate >= 23 cells; no strict ring below PL22 - 12-09 09:24
- [x] front power for the PL22 record (ptower/): stickies' RBs from twin rear hosts (k = 2 serves A and B) -> hosts
      +7 = 22; power plate D >= 20 cells; record bodies cannot be re-routed smaller (rip.py) - 12-09 09:50
- [x] C'-less template (mmwpull idea #4) on the record placement: X never carries, V re-adds 4-5 cells - 12-09 09:55
- [x] pull-twice 6-ring (ring6p/build6.py): template level clean, routing > 5 s even for the 3-ring - 12-09 10:00
- [x] W3 (n4_18, load 22): superseded by the tight 12-ring (closed three-class cycle without towers, load 20) - 12-09 15:15
- [x] PL20 as a 2-fold 6-ring (tight 6-rings, rot180), 80/80, banked pl20/push_pull_mmwmmw_tight6 (108 blocks)
- [x] E pads / cheaper K ext link: E costs more than it saves (lane cell behind pusher ~4 cells, K-column E cell drags
      the successor's RB); 13 = 10 elements + K@0 + 2 joins - 12-09 18:05
- [x] carry-segment theory (tools/segs_of.py, ptp/segcover.py): covers with 4-5 riders exist but need predecessor
      carriers; column argument shows the template's best is 13 + 6; push-push gives 5/5/5/5 at >= 15 cells - 12-09 18:24
- [x] third-party pusher power, hybrid tight/reversed cover (5/5/5/5) and one-run predecessor carries: all blocked
      (geometry / power timing); PL19 bank files re-audited - 12-09 18:31
- [x] bridge-free hybrid layouts impossible (class mod 3 proof, hyb/hring.py); one-bridge hybrid ties at 14 + 5 = 19 - 12-09 18:34
- [x] 19:15 update: report PL19, ask whether ring-driven front towers (no own engine) may carry ring riders - 12-09 19:15
- [x] ptp/FLOOR.md (PL19 floor write-up) - 12-09 19:16
- [x] extension n4_22 Unit A4: 4-cell plate, endogenous load 4 (n4_15: 8), 80/80 both orders - 12-09 19:22
- [x] try the power-body trick on n4_17 / n4_19 / n4_21 plates: n4_21 already has it, n4_19 gains nothing (path), n4_17 max set by Q/towers (NOTES 19:26)
- [x] n4_23: PL19 ring body as an extension fixture, 80/80 both orders (19:34)
- [x] n4_24 (Unit H): mmwmmw plate driven by wmwmmm-class helpers, no mmmmww body, 80/80 (19:43)
- [x] n4_25 (Unit H2): observer-powered pushers, plate 8 cells, every load <= 10, no mmmmww (19:49)
- [x] 20:06 progress update (main chat); R2 invalid (fire-slot drag) recorded in FLOOR.md
- [x] tools/carry_table.py: carry segments + fire-slot validity for any carrier word (shared tool, README)
- [x] closed Unit H2: skeleton clean (closedH/closedH.py) but helper power + contacts cost >= 16 cells + 4 riders >= 20; dropped (20:09)
- [x] HANDOFF.md with a next-session prompt (20:15)
- [x] USER RULING 20:25: front bodies of other words MAY carry ring pistons ("100% yes, this is what I WANT") - main direction now
- [x] helper-carried ring: n4_26, PL19 ring with 11 wmwmmm-class helper carriers, ring bodies 11 cells, load 15, 80/80 both orders (21:00)
- [x] drive the helpers: first attempts (hring/drive.py): one helper drives itself but ring max 20; plan in NOTES 21:13 (local helper groups)
- [x] helper groups: global slot floor 5 (ring + 11 helpers); pairs never close; capped local drives fail (no room behind the ring) - NOTES 21:16
- [x] next-session prompt in HANDOFF updated for the helper direction (21:16)
- [x] 12-ring helper placement (t12_help.pkl): 24 helpers (2 of them mmmmww class), no more room per body; not pursued (21:35)
- [x] accumulate helper drives (hring/acc.py, sym.py): 2 of 11 at cap 18, 4 of 11 at cap 20, the rest fail at cap 22 (NOTES 21:41)
- [x] half strip / ring-only repair / two rings carrying each other: 19 / 19 / 4 of 24 covered - dead ends (NOTES 21:41)
- [x] FRONT POWER: drop only the front RB -> ring 12 cells, load 18, 12 power pulses from 2-cell front bodies: n4_27, 80/80 both orders (21:51)
- [x] front engine at slot level: {wmwmmm, mmmwmw, mwmwmm, wmmmwm} close alone, rider floor 5 (NOTES 21:55)
- [x] build a ring body with helper carriers as an extension (n4_26 load 15, n4_27 load 18)
- [x] front engine: 4 wmwmmm-class bodies in a dense cluster in front of the ring, passing the 12 RBs of n4_27 (closed PL18 flyer): assessed, not built - every optimal plan needs contact graph K4, which has no 2-fold symmetric planar layout; without A-B the floor is 7 and the hubs C, D supply ~10 carrier cells each (NOTES 01:35)
- [x] HANDOFF prompt: front-engine direction (21:55)
- [x] mmmmww tower front for n4_27: assessed on paper, needs 6 screws whose rear hosts can't all reach the 6x5 front face -> >= 19; not built (NOTES 00:12)
- [x] wmwmmm-class front engine (main research project): six-phase screw (screw6w/) and 4-word front analysed - grid router >= 19 connected, tight layouts block the f-1 sticky carrier, octahedron / K4 contact graphs have no symmetric planar layout, single sheets impossible; tools/contact_plans.py (NOTES 01:01-01:35)
- [x] HANDOFF prompt: point to n4_29 and the contact-graph results (01:37)
- [x] local closure of n4_29 helpers: per helper, plans with carriers restricted to its spatial neighbours (contact_plans), to see which placements can ever be driven - 23 of 25 close at contact level, f_X0Qb / f_X3Qb never (NOTES 01:39)
- [x] front bodies take more ring duties to go below 18: n4_28, ring cut to x <= 1 (9-10 cells), load 14, 80/80 both orders (00:29)
- [x] n4_28 + n4_26 rear duties: n4_29, ring 7-8 cells, load 10, 80/80 both orders (00:35)
- [x] rear RB (pusher power) on helpers too: not possible for the pusher each ring RB powers in its own body (helper RBs there touch ring glue); 10 stays (NOTES 00:44)
- [x] first closed W-class engine at any PL: bank/pl56/wmwmmm_screw6.flyer, six wmwmmm rotations, 80/80 at PL56, fails at 55 (free-cell joins; NOTES 02:00)
- [x] lower the W engine: skeleton MST 23-28 join cells per body, CP-SAT warm start keeps 56, other grids 63-76, cube layout not symmetric (NOTES 02:06)
- [x] two tower engines in front of n4_27: paper check, no better than one (NOTES 02:07)
- [x] check that no older bank flyer already has a W-class engine: ab_push_pull_9body (PL71/85) has W bodies mixed with T and M; the PL56 screw is the first all-W engine (02:16)
- [x] ring + tower front designed together: swapped ring materials bring the engine 1 block closer, but at most 6 of 12 stickies get power at any phase, even with 3 fingers (NOTES 04:10)
- [x] tower power layer spec: 12 tower bodies (T0..T5 twice, rot180 without time shift), one RB each, directly in front of each sticky, all checker-clean (NOTES 05:09)
- [x] 12-body tower engine with feet in those columns: first a six-tower screw (tscrew/); naive grids give loads 68+ or collide (NOTES 05:16)
- [x] extension n4_30: tower-word power bodies on the n4_27 ring, 80/80 both orders at 18 (NOTES 05:26)
- [x] mixed_screw structure: hill-climbed, irregular schedules, outside the slot model (NOTES 05:35)
- [x] ring at 17 keeping both RBs by shedding one pad per body (s1t/): front pads are structural, X2Qb/X5Qb uncarriable, only rear sheds connect (NOTES 05:45)
- [x] extension n4_31: n4_27 powered by four tower words, 8 front bodies, 80/80 both orders at 18 (NOTES 05:50)
- [x] engine for n4_31: paper only. Twelve-body bipartite double cover (S hosts only H) removes the same-material problem, but each body keeps 6 lanes on 4 sides (~20 per body before feet); not built (tscrew/README.md, NOTES 05:57)
- [x] ring spare (16-load slots) as carrier for a W front: no help at exact-carrier level; correction: two 4-body clusters (one per half ring) escape the K4 layout argument, cell count still blocks (NOTES 06:16)
- [x] evidence re-run 06:2x: PL19 tight6/tight12 80/80, PL56 screw 80/80, n4_26..n4_31 80/80 both orders
- [x] extension n4_32: front pad shed + one relink cell per body keeps both RBs (13 + 5 = 18); 12 single-slot sticky carries by 6 front cells of two words; 80/80 both orders, fails at 17 (NOTES 06:29)
- [x] n4_32 closure: no 2-3 word set closes, 4 W words (K4, floor 5); mixed_screw can't reach the Pb duties; no sheet stack for the W cluster (NOTES 06:29, 06:33)
- [x] n4_32 carriers enclosed (Pb carriers face the 6-ring's centre); feng 4-body W cluster joined at 54-57 (NOTES 06:35-06:40)
- [x] extension n4_33: 12-ring version, 16 even-tower carriers (wwmmmm, mmwwmm), rot90 symmetric, all open to the front; 80/80 both orders at 18, fails 17 (NOTES 06:49)
- [x] extension n4_34: n4_33 for the other tower phase (mwwmmm, mmmwwm; parity is relative to engine start phase, NOTES 07:06); 80/80 both orders at 18, fails 17; odd towers close with 2 more words, floor 5 (NOTES 07:04)
- [x] ring self-carry of the 12-ring's open duties: load 19 (run-start carries charge the heavy slot; s1t/ringself12.py, NOTES 07:09)
- [x] n4_34 carrier map: T3 cells in the hollow, T1 outside the corners (NOTES 07:11)
- [x] pusher-pool ring on paper: legal in sim, 12-cell template, offset obstruction around the class cycle (NOTES 07:13, 07:19)
- [x] 10:11 progress update given
- [x] evidence re-run 10:15: PL19 rings pass at 19, fail 80/80 at 18; PL56 screw passes; n4_32..n4_34 80/80 both orders (NOTES 10:15)
- [x] 12-ring rbshare: no RB powers another body's pistons (NOTES 10:13); pool offset sums for all provider types (NOTES 10:14)
- [x] pool step verified in the simulator (pooltest.py, NOTES 10:16)
- [x] extension n4_35: 12-ring front power by T0 / T2 / T4 only, 80/80 both orders at 18, fails 17 (NOTES 10:20)
- [x] n4_35 power bodies open to the front, 3-6 steps (tfront/open12.py, NOTES 10:22)
- [x] symmetric tower fronts: rot90 centres never match mixed_screw's; one parity powers at most 5 of 6 sticky classes on the 6-ring; ring spare cannot carry tower pistons (NOTES 10:24)
- [x] extension n4_36: 6-ring one-parity (odd) front by mixing RB drop + pad shed, 80/80 both orders at 18, fails 17; X0Pb carrier enclosed (NOTES 10:28)
- [x] 6-ring one-parity splits: b1 variant also blocked by the axis pocket (2, 2..3, 1): +x exit drags a moving piston, other sides occupied or glue contact (NOTES 10:29)
- [x] extension n4_37: 12-ring at ring load 17 (pad shed + RB drop), front of T0/T2/T4 only, all 40 front bodies open; 80/80 both orders at 17, fails 16 (NOTES 10:36)
- [x] extension n4_38: n4_37's front merged into 16 bodies (tfront/merge12.py), 80/80 both orders at 17, fails 16; 6-body merge: T2 joins, T4 not within 5 s (NOTES 10:50)
- [x] slot level: even-tower front vs n4_37's ring closes at 3 riders with the ring at 18 (slot_closure --given/--base/--cap, NOTES 10:53)
- [x] extension n4_39: n4_37 with light power bodies (4-7 cells) + 16 carriers, 80/80 both orders at 17, fails 16 (NOTES 11:00)
- [x] T0 front body: budget 16 at load 18, Steiner bound 18 -> no PL18 with n4_37's carrier words + per-quarter even-tower front (NOTES 11:05-11:07)
- [x] other carrier words on the same cells (T4 Qb, T0 X0Pb, T2 X1Pb): bounds 10/12/14 fit alone, sequential builds clash (NOTES 11:12)
- [x] Dec 10 11:59 final: NOTES, RESEARCH_LOG, CHECKLIST, commit, final report (done late, 12-12 21:46)
