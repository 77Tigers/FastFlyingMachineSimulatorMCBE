# Graphs written by hand (2026-12-24)

Goal (user): write many graphs by hand, no generator, build them, and keep the most interesting and the most
promising. All are 4 moves in 12 ticks (3.33 bps), where the record is PL15.

138 graphs written, 112 built. They are in `batch1.txt` to `batch4.txt`; the ones worth keeping are in `best/`.
`python run.py EXE OUT SECONDS FILE..` builds a file of graphs with `graph-construct`.

**PL15 is not broken; two new graphs equal it.** The five flyers in `best/` pass all 80 cases at full speed. Not banked.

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

## Next

- PL14 needs a lighter core. The tails do not take load off the core so far.
- Let the light ends (9) do work for the core. Two tries (`tails_4_4_pulled`, 20,000 steps, and `tails_pulled_near`,
  400,000 steps) were worse.
