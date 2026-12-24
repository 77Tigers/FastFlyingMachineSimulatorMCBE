# Graphs written by hand (2026-12-24)

Goal (user): write many graphs by hand, no generator, build them, and keep the most interesting and the most
promising. All are 4 moves in 12 ticks (3.33 bps), where the record is PL15.

280 graphs written, 250 built: round 1 is `batch1.txt` to `batch4.txt` (138, 112 built), round 2 is `batch5.txt` to
`batch11.txt` (142, 138 built). The ones worth keeping are in `best/`.
`python run.py EXE OUT SECONDS FILE..` builds a file of graphs with `graph-construct`.

**PL15 is not broken; four new graphs equal it, one with only 6 segments.** The twelve flyers in `best/` pass all 80 cases at full speed. Banked: `h1_len3`, `h1_len8`,
`u_two_h1_ahead1`, `loops3_rear_pushes_one`, `heart3`, `heart_ring_drive`, `chain13_start_open`, `mutual2_pull4`, `y_two_backs_long`.

Notation: words `A` = mmmmww, `K` = mmmwmw, `G` = mmwmmw, the number is how many slots of 2 ticks later. Then, for each
segment, who moves it: `3p2` = segment 3 pushes it twice, `3l1` = segment 3 pulls it once.

## Promising

| Graph | PL | Loads | Steps |
| --- | --- | --- | --- |
| `tails_4_4` | 15 | 15 x6, 14 x6, 12, 12, 9, 9 | 1.2 million |
| `tails_5_5` | 15 | 15 x10, 14 x4, 13 x4 | 400,000 |
| `chain13_start_open` | 16 | 16 x3, 15 x3, 14 x3, 13 x3, 12 | 1.2 million |
| `tails_3_2`, `tails_4_3`, `tails_pulled_near`, `screw_long_tails` | 16 | | 80,000 to 400,000 |

- **Tails.** A core where every segment is both pushed and pulled, with chains hanging off it. In a chain each segment
  gets all four pushes from the next, and the last segment moves nobody. The ends stay light (9), the core stays at 15.
- **Chain with a ring at its end.** An open chain: each segment gets 3 pushes from the next and 1 pull from the previous.
  After 80,000 steps only the ring that closes it is heavy (17, 16, 16, the rest 10 to 13). A longer build spreads the
  load: PL16. A ring of 6 or 9, or a ring that only pushes, gave PL17 to PL19, but in builds of 20,000 to 80,000 steps.

## Interesting

| Graph | PL | Why |
| --- | --- | --- |
| `heart3` | 22 | three segments: a mmwmmw one and two opposite mmmmww ones that help each other |
| `heart_ring_drive` | 19 | two mmmmww rings half a cycle apart, joined by one mmwmmw segment |
| `mutual2_pull4` | 24 | only two segments, both mmmwmw, moving each other |
| `g_belt_hanger` | 18 | a mmwmmw segment moved by two separate mmmmww rings |
| `k_guest_works` | 18 | a mmmwmw segment inside a mmmmww ring |

Rings with phases an odd number of ticks apart almost never build; `gaps2325_ring4` does, at PL52.

## Round 2: make the chains help the core, small cores, two loops

What the core of the screw costs: two busy segments make 7 moves per cycle for others (4 is the average), and four
"gluey" ones make 3 but have 10 to 11 glue. (The two tries of round 1 helped the chains, not the core.)

| Graph | PL | Loads | Steps |
| --- | --- | --- | --- |
| `h1_len3`, **6 segments** | 15 | 15 x4, 14, 13 | 400,000 |
| `h1_len8`, 11 segments | 15 | 15 x4, 14 x3, 13, 12, 11, 10 | 500,000 |
| `base_tails_3_3`, 12 segments, to compare | 15 | 15 x6, 14 x4, 12, 12 | 400,000 |
| `hubs1` (= length 4) | 16 | 16, 15, 14 x4, 13 | 400,000 |
| `h1_len5` | 16 | 16, 15, 15, 14, 14, 13, 11, 10 | 400,000 |
| `s_len11` | 16 | 16, 15, 15, 14 x3, 13, 13, 12 x4, 11, 10 | 400,000 |
| `chain_relief_far` | 16 | 16, 15 x4, 14, 14, 13 x4, 12, 11 | 400,000 |
| `v_ahead1_leaf`, two loops | 16 | 16, 16, 15 x6, 14 x3, 13, 11 | 400,000 |
| `u_two_h1_ahead1`, two loops | 16 | 16 x3, 15 x5, 14 x3, 13 | 400,000 |

- **One busy segment instead of two** (`h1_*`): a ring of three with one chain hanging off it. The start of the chain and
  the segment after it pull the ring. The best shape found: only the ring and the start of the chain are heavy.
  Other seeds with 1 million steps: `h1_len3` twice PL16, `h1_len4`, `h1_len5` and `h1_len6` PL16, `h1_len8` PL15.
  Nine more builds of 300,000 steps: `h1_len3` and `h1_len4` three times PL16 each, `h1_len5` twice PL16, `h1_len8` PL15.
  In most of them only one segment is at 16. `h1_len8` was PL15 in four of five builds (best: 15 x4, 14 x3, 13, 12, 11, 10), `h1_len3` in one of six.
- **Three busy segments** (`hubs3`): PL16 with 80,000 steps. No better than one or two.
- **The end of a chain does the push of a busy segment** (`b_*`, `c_*`): PL18 to PL20. Closing a chain into a loop costs more
  than the relief gives. The end doing one pull (`a_*`): PL17 to PL19. Most of these had 20,000 to 80,000 steps, but
  `base_tails_3_3` gets there faster.
- **Fewer pulls** (`d_*`, `nohubpull_*`): PL16 to PL18. The pulls are needed.
- **The chain takes one push from a gluey segment** (`s_*helps*`): PL16 to PL21, worse.
- **The user's two loops, one ahead of the other** (`loops*`, `two*`, `u_*`, `v_*`): it works. Two rings of three joined by a
  single arrow: PL18 (`loops3_rear_pushes_one`, `loops3_ahead1_one`). Every extra connection makes it worse, up to PL26.
  Two `h1` flyers, one 2 ticks ahead, joined by one pull: PL16, also with chains (`v_ahead1_front_long`).
- **A pull from far away** in the long chain (`chain_relief_far`, 7 pulls 11 instead of 10): one segment at 16.

## The back pulled, the front pushed (the user's idea, `batch12.txt`)

- In `h1_len3`, `h1_len8` and the PL15 screw nothing in the back half gets more than one pull. The rearmost segment is
  pushed 3 times by a segment ahead of it, which has to reach around it. These two have the most glue (10 and 11 cells).
- A mmmmww segment `A_j` can pull another one only at slot j-1 (simple pistons). So four pulls for `A0` need `A1`, `A2`,
  `A3` and `A4`: segments an odd number of slots apart. A chain of pushes stays on even slots, so it takes two chains one slot apart.
- `y_two_backs_long` does that: two backs, 4 pulls each, all others 4 pushes, nobody is pushed from ahead: **PL17**
  (17, 16 x6, 14), 8 segments, 400,000 steps. Separate roles before: PL22. Without the extra ends PL19, with longer chains PL18.
- Half way (the back gets 2 pulls and 2 pushes): PL16 with 11 segments (80,000 steps), PL17 with 6.

## Round 3: one hour (2026-12-24, 02:40 to 03:40)

Goal: PL14 at 3.33 bps, and new shapes. Rules: graphs written by hand, bank what is novel after the 80 cases.

| Lead | Status |
| --- | --- |
| 4. mmwmmw (and mmmwmw) segments that pull more than once | open |
| 1. The back pulled, the front pushed: spread the pulls | todo |
| 2. The two backs share: the front one is pushed too | todo |
| 3. The back of the PL15 flyers gets 2 pulls and 2 pushes | todo |
| 5. The ring of three of `h1` at 14 | todo |

## Next

- The ring of three in `h1` is the only heavy part. It has two gluey segments (10 to 12 glue) and one busy one. PL14 needs
  that ring at 14; the chain can be any length.
