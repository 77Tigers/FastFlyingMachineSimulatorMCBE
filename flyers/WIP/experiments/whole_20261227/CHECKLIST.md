# Session of 2026-12-27, 21:30 to 24:00: N3 at PL9 or N4 at PL13
Goal: a whole flyer, 80 of 80 cases. Rules: CLAUDE.md. N4 first (8 blocks too many for PL13), N3 is 13 too many for PL9.

| step | state |
|---|---|
| evolve.py from the two roots 2 ticks apart (N4), bank what is PL14 | done: PL15 overall, 7 too many for PL13 |
| final report to the user | open |
| tubes and short pulled backs at N3 and N4 | later |
| hub inside the ring at N4 | later |
| notes, bank, commit | later |

Log:
- 21:33 evolve.py (graph and blocks in turns) on N4 from five of our own flyers, 40 min, out/evolve_n4
- 21:35 N4: 8 -> 7 too many for PL13 after 4 minutes, with 24 segments (graph and blocks in turns). Started the same at N3, out/evolve_n3
- 21:39 bug in evolve.py: ten steps shared one file name, so flyers could be mixed up (out/evolve_n?_mixed). Fixed, started again. The flyer with 24 segments was checked: 80 of 80, 7 too many for PL13
- 21:55 N3: solver proves that the root of our best graph cannot lose a block (7 segments free, 2 blocks of room). So other core graphs: swaps.py (all single changes and pairs in the core) and knockout.py
- 22:08 theory: heavy = more than two partners. Fewest possible without a push loop: a FAN (root pulled by m in a row, one ladder). Best N3 graph so far is one. fan.py enumerates: 72 at N3, none at N4. All 72 built short: two at PL11 with 5,000 steps (14 segments). Long builds running (out/fan/long3.log)
- 22:18 N3 fan with 11 to 12 segments: one block from PL10 (evolve_fan); solver: the whole 11-segment fan not PL10 within 2 blocks (73 s). The PL10 of the bank: 6 extra partners but the root gives only 2. Now rows with 3 to 5 extra and a root that gives at most 2 (out/row/light*)
- 22:21 KEY: N3 root (only pulled) at 9 impossible within 2 blocks even if partners may weigh anything (2 flyers); never below 10 in any build. N4 root at 13 is possible (27 s). So N4 is the better goal. Asking the same for the other N4 core segments (root_alone.py)
- 22:28 near.py: thinner graphs with links only between segments that are near each other in the real flyer; 100 built from its blocks (out/near_n4)
- user: several roots, laid out cleverly; tilings. N4: two ladders of different parity, each its own root, could drop the 4-partner ties. thin.py ROOTS
- 22:43 strain.py: every link wants its source 2.7 blocks behind (push) or ahead (pull); the leftover of a graph predicts the level as well as the estimate, together error 0.84 -> 0.59 (N3), 1.31 -> 0.99 (N4). Climbing with both gives N3 graphs that really build at 10.8 to 11.0. N4: climb5.sh
- 22:48 est5: 56 N4 graphs from estimate + strain, many at 14.8 to 15.0 with 10,000 steps like the record graph (14.8). Knock-out running (out/knock5.log)
- 23:00 user: two roots 2 ticks apart, N4: 15.7 with 10,000 steps (other two-root graphs 18.9+, record graph 14.8). Climb from those: rounds r2
- 23:07 climb from two roots: 15.9, not better than by hand. N3 two roots 2 ticks apart 11.0 (random 12.0, one root 10.8). Now the new one-root cores in evolve.py without the record (out/evolve_cores)
- 23:15 evolve_cores: PL14 with 22 segments within a minute from a PL15, but same core as the record (out/same_core.py), so no new core. Banked twenty_four_segments_333 (7 too many) and twenty_two_segments_333 (10). Now only really different cores: out/evolve_other
- 23:22 the other cores turned into the record's core by themselves; now with that core banned (out/evolve_ban)
- 23:35 other core at PL14, 11 too many for PL13, banked twenty_three_segments_other_core_333. evolve.py from the two-root graphs until 23:52 (out/evolve_roots2): 15.7 -> 14.67 in 3 minutes, 9 too many for PL13
- 23:43 two roots: 7 too many for PL13, as few as the record, PL15 overall, 80/80
- 23:52 single changes and a knock-out from there: nothing better. Solver: root 1 not at 13 within 2 blocks
