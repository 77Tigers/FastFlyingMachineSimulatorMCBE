# No loop of pushes: roots that are only pulled (2026-12-26, 00:40 on)

**Why.** The user: big flyers with more complicated backs, and segments that are only pulled, are what is between us and PL14 at 3.33 bps. The evidence: the best 3 bps flyers (bank, PL10, 19 and 21 segments) have no loop of pushes at all. Most of their segments are pushed twice and pulled once, and one is only pulled.
All our PL15 at 3.33 bps rest on a loop of three pushes, and of the 23,000 builds at that speed in the database only 976 had none, all of them small (5 to 7 segments, PL16 at best).

**How** (any speed, moves in a row). A push comes from a segment that starts 4 ticks later, a pull of move k from one that starts 2 k ticks later. So a chain of pushes that ends at the back needs a root there that is only pulled, by segments in front. Where 4 ticks do not lead through all starts (3.33 and 2.5 bps) there are two chains, each pulling the
root of the other. `roots.py`: chains, the builder chooses who pulls. `rules.py`: every segment is moved by the same rule; all rules estimated, the lightest and random ones built. `ladder.py`: the best rule, for any lengths.

**Found: the ladder.** Every segment pushes the next one, which pulls it back once. 3.33 bps, one short build each:

| segments | 4+4 | 5+5 | 6+6 | 8+8 | 10+10 | 12+12 |
| --- | --- | --- | --- | --- | --- | --- |
| worth (best of 2) | 18.0 | 18.0 | 16.8 | 15.8 | **15.3** | 15.8 (needs more steps?) |

More segments are lighter, as the user expected. The other rules are worth 16.8 and more; the estimate said 17.6 to 18.2 for all, too heavy for the best one (17.6, built 15.8). Letting the builder choose the pullers freely gives PL17 to 18.
The same rule: 11.0 at 3 bps (12 segments, one build; best known 9.98), 7.6 at 2.5 bps (best known about 6).

**Longer builds (120,000 steps, 3 seeds, 14 minutes in all) give PL15 straight from the graph**, no polishing: 9+11 is worth 14.68 (three segments at 15), 13+13 14.84, 16+16 14.86, 10+10 14.91. All fly the 80 cases. In the bank: `pl15/ladder_of_20_without_a_loop_333`. The record with a push loop is 14.30, after days of searching.
13 minutes of `explore` from each of three: 15.26 to 14.87, 14.84 and 14.68 stay as they are. The explorer is not the tool for this; seeds and lengths are.

**The roots are the heaviest place** (15 in both). Who pulls them: the nearest that can is best by far. If one move of both roots is pulled by the second nearest it costs 0.8 to 1.7, if all are 1.9 (9+11, one seed each). One root has to pull the other: `ladder.py .. roots` tries to spare it that.

## 01:20 to 01:45: what is heavy, and one root instead of two

- **All lengths give PL15**: most of 28 more builds with 7+11 to 14+14 (120,000 steps) are worth 14.8 to 15.5; best 10+14 with 14.80. More than 20 segments buy nothing.
- **The heavy places are always the same.** Over 46 builds the root and the third segment of each chain (it pulls the root and the second one) are 15 in most of them, the front ends 12 to 14. So it is the back that has to change.
- Another puller for one move of one root (16 variants at two lengths, 2 builds each): 0.4 to 1.7 worse, every one of them. The solver finds nothing at 14 around the best flyer either (33 sets of up to 3 segments, one block of room: all impossible).
- **One pull, one partner.** For all words with four moves (up to 3 rests) and for all with three at 3 bps, no segment can pull another one twice in a cycle, so a root has as many partners as moves (counted with `graph-construct options`, which leaves out pistons that stay out for longer or go more than one way).
- **One root is enough with a bridge** (`trees.py`): a segment such as mwmmmw is pushed three times by one family of starts and pushes the other one three times. First try, 19 segments: worth 15.75 (30,000 steps; the ladder of 20: 15.3 and 15.5). The estimate had it 0.7 lighter than the ladder; it is not.
- `breed.py`: changes graphs a little and judges them by short real builds, since the estimate cannot rank these.

## 01:44 to 02:00: how many chains (the user's questions), and the first breeding

Same tools and steps for all (`trees.py --shapes`, `wheel.py`); a shape 2:4:4 is a chain that splits after its second segment into two of four. What the best of the builds is worth:

| | roots | 30,000 steps | 120,000 steps |
| --- | --- | --- | --- |
| two chains, 10+10 | 2 | 15.3 | 14.9 |
| two chains that split, 2:4:4+2:4:4 | 2 | 15.9 | 15.6 |
| two chains that split near the front, 7:3:2+7:3:2 | 2 | | 14.9 |
| two that split at the root, 1:5:5+1:5:5 | 2 | 17.2 | |
| three chains, 7+7+7 | 3 | 17.2 | |
| four chains, 6+6+6+6 | 4 | 18.5 | 17.6 |
| six chains in a ring, 6x5 (best of 27 ways to pull the backs) | 6 | 17.8 | |

**Every segment that is only pulled costs**: it needs four partners, and has to be reached back to four times. A push needs exactly 2 rt between the starts, so 4 rt between two chains gives the same three starts again and no pullers for the moves at 1 and 3 rt.

**Breeding works** (`breed.py`, 25 minutes, 731 builds of 20,000 steps, 538 graphs): the starts were worth 15.6 to 16.1 with so few steps, the best graphs 14.96 (three builds), the luckiest flyer 14.56 with two of 21 segments at 15. That flyer has **one** root, a split right behind it, and a bridge (a segment with another word) from one family of
starts to the other: the bridge of `trees.py` and the split together, found by itself.
