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
