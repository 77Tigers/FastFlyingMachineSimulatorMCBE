# Segments with two starts beside a mmmmww loop

**Answer: no, not for the goal.** A segment with two starts does power two kinds of pulls, and it saves blocks when it is the *only* helper. But beside the best mmmmww graph it costs 4 to 5 blocks more above 14: its moves need a second partner, and
that partner's glue and its own cost more than the power that it saves. The lightest flyers here have mmmmww only.

2026-12-25. A = mmmmww, K = mmmwmw, G = mmwmmw, the number is how many slots of 2 ticks later. "Above 14" = all blocks above 14, summed over the segments. Errors are one standard error. Everything built from nothing
(`build.py`, graphs in `graphs.txt`, all tables in `results.txt`), 40,000 steps and 4 to 8 seeds unless it says otherwise. Nothing starts from the bank.

## Who can do what (paper: `jobs.py`, `pairs.py`)

- The theory holds: a redstone block of a K or G starts two turns per cycle, 4 ticks (K) or 6 ticks (G) apart. K0 fires slots 0 and 4, so it has the right phase for two of the three pulls of a loop of three.
- K gets three of its pushes from one segment, but its lone move from **another** one. mmmmww gets all four from one. G gets two from one segment and two from another, half a cycle apart, and in a loop A0 A2 A4 there is none half a cycle apart.
- G alone can push two A half a cycle apart all four times, and they push it twice each: the **hub** (`g1`: A0, A3, G1), a closed back of three segments.

## Against the same graph with mmmmww in that place

Blocks above 14 in all; minus is good for two starts.

| Place of the segment with two starts | graphs | with it | with mmmmww | difference |
| --- | --- | --- | --- | --- |
| **the bare back**: hub A0 A3 G1 against a loop of three A | `g1`, `loop3` | 7.2 | 8.8 | **-1.7 +- 0.2** |
| the only helper of the loop, pulls once (K) | `k1_a2`, `helix1` | 11.7 | 14.3 | **-2.7 +- 1.0** |
| the only helper, gives power only (K) | `self3_k`, `self3_a` | 11.4 | 13.0 | -1.6 +- 0.7 |
| the same loop without any helper | `self3` | | 10.4 | lighter than both |
| idle end of the best front, 5 A before it (K0) | `pw_k0_p`, `helix2_a4` | 9.4 | 5.5 | **+3.9 +- 0.8** |
| the same, other phase (K2) | `pw_k2`, `helix2_a4` | 10.0 | 5.5 | **+4.5 +- 0.6** |
| K that gives one segment a second pull, in place of the idle end | `core_a`, `helix2_a4` | 9.2 | 5.5 | **+3.8 +- 0.6** |
| the graph of the bank's PL15 core, with K, against the best one with A only | `core_climbed`, `bank6` | 9.8 | 4.6 | **+5.1 +- 0.4** |
| idle beside a bare loop, no pulls to power (K; 20,000 steps) | `loop3_idK`, `loop3_idA` | 13.4 | 12.0 | +1.4 +- 0.6 |
| the same, a second one behind it | `loop3_idKK`, `loop3_idAA` | 19.8 | 14.6 | +5.2 +- 0.8 |
| idle beside the hub (G; 20,000 steps) | `g1_idG`, `g1_idA` | 15.8 | 12.0 | +3.8 +- 0.8 |
| gives power for the pulls of the hub (G), against one A | `cross_f`, `cross_1A` | 12.8 | 15.0 | -2.2 +- 1.3 |
| the same, against two A (one segment more) | `cross_f`, `cross_2A` | 12.8 | 14.8 | -1.9 +- 1.0 |
| the same with one pull each, against one A / two A | `g1_f`, `g1_1A`, `g1_2A` | 10.7 | 11.8 / 11.0 | -1.1 +- 1.1 / -0.3 +- 2.1 |
| end of both chains of the hub (G), against two A | `hb_G`, `hb_2A` | 7.8 | 9.2 | -1.3 +- 1.2 |
| 7 segments: hub with two chains against loop with one chain (not the same graph) | `g1_hh_b`, `bank7` | 8.0 | 5.2 | +2.8 +- 0.9 |

The bank graph `core_climbed` reached 3 too many by a climb and polishing; this table is about short builds from nothing. The rows about power for the hub (`cross_f`, `g1_f`, `hb_G`) are within 2 errors, so weak.

## Which segment pays, and why

- **The segment itself and its second partner.** `pw_k0_p` against `helix2_a4`: K 14.8 where the idle A has 12.5, the segment that pushes it (h2) +1.5, the one that makes the lone move (a0) +1.2.
- **Its power is used mostly for itself.** In `core_a` K powers 3.9 own pushes and about 1.2 pistons of others. As the only helper (`self3_k`) K powers 1.0 of the loop's three pulls, A only 0.4: that is the gain. With three A in front all three phases are
  there already, and nothing is left to gain.
- **A segment that pushes another and also pulls it is the dearest thing found** (+14 for `ge`, where two are pulled in their second move by the G that they push; `loop3_s`, each neighbour pushes and pulls its victim: +25.7 +- 0.7 on a loop of three).
  The same for a K whose pusher also pulls its lone move: 20.8 against 13.5 (`k1_a2_l`, `k1_a2_d`, 10,000 steps).
- "No reach by the law" is not enough: `ge`, `g1_k`, `hub_kf`, `fg4` fit exactly on paper and are 10 to 30 worse.
- **The hub ends at x and y.** After climbs every other segment is at 14 or less, and x and y stay at 17 (least 6 too many). When they count 6 heavier (`relief.py`) they get to 15.8 on average, the best 15 and 14, but the others go to 18 to 22. In `bank6` the
  three of the loop get to 14.8 the same way. So the hub starts lighter but takes help badly.
- One G can hold two loops of the bank's kind half a cycle apart (`two6_G`, 11 segments, least 8, so 4 per loop, `bank6` 3 to 4): one segment fewer, but the two idle ends were the ones with room to spare, so it does not help PL14.

## Flyers (built here from nothing; none is a record, none banked)

| File | Graph | Loads | Above 14 | Check |
| --- | --- | --- | --- | --- |
| `mmmmww_only_from_nothing.flyer` | A only, `bank6`, 120,000 steps | 15 16 14 14 14 11 | 3 | 80/80 clean, 3333 blocks in 10,000 ticks |
| `mmmmww_only_climbed.flyer` | A only, `bank6` graph, climbed | 15 16 14 14 13 14 | 3 | 80/80 clean, 3333 blocks in 10,000 ticks |
| `core_with_mmmwmw.flyer` | five A and one K, climbed | 16 16 15 14 14 15 | 6 | 80/80 clean, 3332 blocks in 10,000 ticks |
| `hub_7_segments.flyer` | hub (one G), two chains | 14 14 17 14 17 14 14 | 6 | 80/80 clean, 3334 blocks in 10,000 ticks |
| `hub_mmwmmw_8_segments.flyer` | hub, second G as end of both chains | 13 12 17 14 12 17 12 13 | 6 | 80/80 clean, 3334 blocks in 10,000 ticks |
| `two_loops_one_mmwmmw.flyer` | two loops held together by one G | 16 15 14 14 15 16 11 15 14 15 14 | 8 | not checked in 80 cases |

## Climbs (`climbs.sh`, `climb3.py`; 10,000 steps per try, only a few minutes each)

mmmmww only: 3 too many (first minute). From the core with K: 6. From the hub: 6. The climbs did not get equal time (A 165 s, K 245 s, hub about 800 s), and A still won.

## Next

1. mmmmww only, 6 segments: `bank6` gets 3 too many with a sum of 84 to 85 from nothing in 27 s; 84 is exactly six times 14. The weight fits, only the sharing out is wrong (h0 weighs 11, a4 16). Find moves or glue that h0 can take over from a4.
2. The hub needs somebody who takes one of the two jobs of x (push g twice, push h three times). Not found; crossed pulls (`hb_cross`) bring x and y to 16 but h and j go up to 16.
3. Not tried: K or G in long climbs with as much time as the bank's core got; odd ticks.
