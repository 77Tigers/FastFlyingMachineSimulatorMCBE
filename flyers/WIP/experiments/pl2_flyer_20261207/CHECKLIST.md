# PL2 flyer checklist (2026-12-07, started 02:30)

Goal (user): build a push limit 2 flyer. Flyer = flies under every update order, rear block
advances forever, nothing left behind. Stopping condition (proposed to the user):
- done: a PL2 machine passing the real-sim check (20 seeds x phases, many periods, min X -> inf),
  then an every-order Lean proof attempt; or a Lean proof that no PL2 flyer exists.
- milestones only (keep going): one fixed order, injected pulses, PL3 reductions.
Timer: 06:30 reminder + `.claude/deadline` Stop hook. Not a stopping condition.

## 1. Understand PL3 `compact_slime`
- [x] 1.1 Trace `flyers/bank/pl3/compact_slime.flyer`: every action, which body moves, load, who fires.
- [x] 1.2 Which move needs 3 blocks at PL3; what exactly fails at PL2.
- [x] 1.3 Read prior PL2 notes (RESEARCH_LOG, formal PL2/Needs.lean, lowpl/lane search writeups).

## 2. PL2 theory (paper first, Lean when cheap)
- [x] 2.1 PL2 move law: push = line of <= 2 blocks or glued structure <= 2; pull = 1 block + glue.
- [x] 2.2 (Lean 23:43: pl2_one_source_adv in formal/Formal/PL2/OneSource2.lean) Port 1.20 (one emitter) to PL2 without glue; find the glue loophole precisely.
- [x] 2.3 Leapfrog at PL2: what pushes can move an emitter, fired by whom (HANDOFF: event reachability).

## 3. Design by hand
- [x] 3.1 Split compact_slime's bodies into <= 2-block bodies; list candidate layouts.
- [ ] 3.2 Real-sim check of each candidate (gadget builder + trace).
- [ ] 3.3 Iterate.

- [~] 3.4 Pick a two-rear-event topology (two packs, or pack + pushed pack), balance it
  (links = pistonless bodies), solve its Y-Z row embedding without triangles, real-sim it.

## 4. Verify
- [ ] 4.1 20 seeds x 4 phases, long runs, min X advances.
- [ ] 4.2 Lean every-order (Formal/Verify.lean flies_of_check, as PL3.lean).

## Log
- 2026-12-07 02:33 checklist written; deadline 06:30; cron reminder 06:30.
- 03:27 1.1-1.3 done (trace, prior notes). Theory so far (paper, NOTES.md):
  - X-only PL2, each body moved once per period: #pistons = #bodies. 2-piston bodies are only
    links [Q, P'] (Q pulls the link's pusher). A pulled observer body ("pack" {g, O} or {O})
    has no piston, so every pack needs a link.
  - Drift: in row units / slime units the observers sit >= 2 cells ahead of the rear pusher, so
    a cycle of "rear pusher powered by another unit's observer" moves forward each step:
    impossible. The rear pusher needs a pack at its own level.
  - Smallest engine found with a pack at the rear pusher's level: 5 pistons, 9 blocks
    (`engine.py`): {P_r} <- Q_r, [Q_r, P'] <- P_r, {S'', Q'} <- P', {g', Q_Pi} <- Q', pack
    {g_Pi, O} <- Q_Pi. The pack fires P_r itself. L = 12 (q = 4).
- 03:20 MILESTONE: `engine.py` in the real sim, pack self-firing P_r, injected Q_r, Q' at 4 and
  P', Q_Pi at 8: **20/20 seeds x phases, 3 periods, start shifted +1 per period.**
  Open: supply those 4 injected pulses (3 hits: Q_r, S''->Q', g'->P'+Q_Pi) from inside.
- 06:30 cron check-in: not done; deadline extended to 08:31. 07:20 theory in HANDOFF.md
  (level power, source placement, rear layer, event reachability, triangles). Gadget
  `rs_arrive.py` 20/20. No self-powered PL2 machine yet.
- 07:31 odd-parity L=7 rear (`rear7.py`) 20/20 with injected forward support (K, W pulses; K, W, T moves).
- 07:44 rod-square rear (`rear7rod.py` L=7, 10 periods; `rear8rod.py` L=8) 20/20; forward part (pulses for K, W; moves of K, W) still injected. RESEARCH_LOG entry added.
- 07:47 stopping condition not met; deadline extended to 10:31 (cron instruction: extend and keep going).
- 08:09 `rear10n.py` (eye link, K and N from one pulse) 20/20 x 6 periods; injected: W pulse, hops of {K,G} and N. Toolbox gadgets g_release, rod_shuttle 20/20.
- 08:42 `core7.py` / `core7line.py` 20/20 x 6: compact core at PL2 with outside sources; only V's pulse + hop injected (one link short). Paper: core + inchworm train, phase ring.
- 21:35 structure theorems on paper (HANDOFF): links are trains, rods never ride with pistons, observers cannot feed slime relays, >= L/2 observer lines, L=6 balance 5v2+8v3=8e2+5e1.
- 21:37 paused at the user's request; timer for 02:35 (Dec 8).
- 22:00 user: claim 1 is false in general (true only in the +X-once monotone model); relabelled. Leaving the monotone model: sideways shuttles give 2 pulses per firing. Deadline 00:00.
- 22:08 slime-free inchworm networks (HANDOFF): closure, fan-out >= 4, in-row L >= 2q+4, corner obstruction.
- 22:15 u = Lc - tau calculus: slime-free inchworm networks impossible (min-z machine has no source). relay_net.py 20/20. Backward pulses need slime pulls or sideways shuttles.
- 22:20 -X sticky shuttle = backward pulse source (u - 2L - 2, u - L - 4); slot economy notes.
- 22:24 shuttle_back.py 20/20 (-X shuttle pulses at 2 and 4 behind/at home). SYNC6 analysis; transport (not pulses) is the PL2 bottleneck.
- 22:28 notes: monotone fan-out geometry (u >= u_pusher - 2), L=6 family size, slime inchworm (3 moves, no slot).
- 22:31 directions written (riders on the PL1 skeleton, core+train+shuttles, L=6 family, Lean).
- 22:33 theorem on paper: no monotone PL2 flyer with period <= 6 (rigid timing, no trains, observer/relay counting vs mover-cycle balance).
- 22:36 train + shuttle pair (Z,Y,V,X,W, one row): all advance, 3 pulses vs 4 fires; W unfeedable by X.
- 22:42 u-sum lemma: train + double shuttle impossible in any network; PL1 riders ~2/17 pulses; power-aware PL2 move game proposed (not run).
- 22:45 Lean MonoL6Count.lean: counting core of the L<=6 monotone theorem checked (arithmetic only).
- 22:48 general causal-cycle frame (non-monotone): step table (dx, dt), cycles need sum = (k, kL); rods = only delay/odd lag.
- 22:49 ledger: observers+shuttles always 1 pulse short; a relay firing >= 3 pistons at once closes the count (9-block target).
- 22:51 rear lemma: a firing rear piston needs a source that visits the rear layer by a -X move (shuttle_back) or a second puller; ledger example corrected to n = 8.
- 22:56 Lean RearSource.lean: powered rear +X piston has a power source beside it in the rear layer (real semantics).
- 22:56 rear lemma corrected: a sideways visitor in Q's arm cell can feed g2 as relay (third rear option).
- 22:57 rear option 1 vs both cores: compact core races at tau 0 (g collects X); slime-free core needs puller chain for [X, W].
- 22:58 race_q2.py: tau-2 race confirmed (8/20 ok, 12/20 Q fails).
- 22:59 rear option 2 sketched: needs Q2 + pullers for S and O; rear neighbourhood is the binding constraint (local ledger next).
- 23:02 Lean rear_source_any: rear sideways pistons may be powered from the next layer.
- 23:02 ledger corrected: compact core is TWO pulses short (Q must be glued); slime-free core [A, Q] is one short, n = 7 example.
- 23:06 rear_visitor.py 20/20 x 8: core [A, Q] self-fired via -X visitor X; W x2, P_W, P_W hop still injected.
- 23:10 rear_visitor_compact.py 20/20 x 8: compact core self-fired, visitor X feeds g2 relay; 22:57 race note corrected.
- 23:11 visitor rears still owe W x2, P_W, P_W hop; shuttle row = second small machine (next session).
- 02:37 u-game search (tools/pl2_ugame.py): rediscovers compact_slime at PL3; PL2 v1/v2: 0 designs (nmax 10-13, L 7-12); v3 running.
- 23:11 near miss: slot observer O2 can time P_W (p = 2) via slime g_P; blocked by {g_P, P_W} advance.
- 23:14 rear_visitor_y.py 20/20 x 8: fully physical (no teleport), 7 blocks, A/Q self-fired, 4 injected pulses (W x2, P_W, Y).
- 23:15 rear_visitor_y capacity exactly full (7 = 7); any extra source needs a new pusher.
- 23:15 new directions list for 02:35 (start from rear_visitor_y.py).
- 23:16 closing rear_visitor_y needs sum (m_j - 2) >= 4; diagonal rows share relay cells.
- 23:17 idea: relay hubs around 4 parallel cores (8 fires / 2 pulses); rear hub R unfeedable.
- 23:18 top lead: rod visitor with fan-out 4 over four slime-free cores; rod-hold timing to solve.
- 23:19 rod timing: rod fan-out works for the A_i; Q_i release locked to the shuttle, need another source.
- 23:21 rod_fan4.py 20/20: one rod visit fires four A-probes (extend 2, retract 4).
- 23:21 four-core rod lead fails by one tick (Q hold release vs rod leaving back cell); rods vs compact core race.
- 23:24 rod_rear.py 20/20 x 8: rod as passive rear (pulled by W once per period) fires A by arrival; 4 injected (W, P_W, Y, Q).
- 23:25 session block (21:35-00:00) summary: theory (monotone L<=6 thm + Lean core, u-sum, ledger, rear lemma + Lean), gadgets race_q2/rod_fan4, artifacts rear_visitor(_compact,_y)/rod_rear (A, Q self-fired, no teleports in _y and rod_rear). Next: 02:35 directions in HANDOFF.
- 23:28 rod_rear4.py 20/20 x 8: 4 cores share one rod rear; 7 injected for 4 cores (1.75/core).
- 23:30 slot observers/rods in rod_rear4 cannot reach W, P_W, Y or Q race-free (one column off).
- 23:31 2.2 one-emitter glue-free PL2 impossibility ported on paper; glue loophole stated.
- 23:32 fixed tick-0 injector removal / trace frame in 4 gadget scripts; results unchanged.
- 23:39 Lean push_ray / push_misses_side' (any direction); deadline moved to 06:00 by user.
- 23:43 2.2 done in Lean: pl2_one_source_adv (general model, no glue, one rod/redstone source).
- 02:37 u-game search (tools/pl2_ugame.py): rediscovers compact_slime at PL3 (20/20 real sim); PL2 v1/v2: 0 closed designs (nmax 10-13, L 7-12); v3 (slime relays, symmetry) running.
- 03:12 v3 done (Q seed nmax 10, L 6-12: 0 designs); v4 symmetric (hub) search and v5 one-injection diagnostic running.
- 03:16 same-row observers added to the u-game power options (model gap); PL3 sanity unchanged.
- 03:40 u-game v7: smooth-stone relays, rod->relay hard power, rod visits (from sim.rs power_stage); v7 sweep running.
- 04:18 rod_relay_visit.py 20/20: rod visit facing a glazed relay holds the probe for the visit (e = W ext + 2, r = W ret + 2), as the u-game models it.
- 04:51 torus mode now also allows shuttle visits (v12 jobs started before 04:51 run without them; v12v_torus4_visits_n8_L9 with).
- 05:01 v7 (grid 5, nmax 9, all options) complete for L = 6..9: 0 designs. v13 (one injected move, grid 5, nmax 8) running; ugame_runs/inject_sim.py real-sims hits with teleported moves (5/5 on a PL3 hit).
- 05:10 min_extension.py 20/20: one-snapshot power still gives extend e, retract e+2 (model's r >= e+2 confirmed; tau-2 race unavoidable for [P, Q, O]).
- 05:17 rodq_inchworm.py 20/20: same-row rod holds Q, retry beats the tau-2 race; added to the u-game (v14 running).
- 05:19 RS (same-row rod) closures: none even with one injected move at nmax 6 (L 7-10); v14 still running.
- 05:45 session end: no PL2 flyer; 245 u-game runs (231 complete), 0 closed PL2 designs; rodq_inchworm.py is the new race-free unit. Stopping condition not met.
