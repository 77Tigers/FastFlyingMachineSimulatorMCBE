# What to do next with a flyer or a graph: one score (2026-12-25, evening)

Agreed with the user (discussion from 20:10 on). The question: there are graphs and flyers, more or less finished, and some computer time. What next?

**The score of an option** is the push limit z at which one could not decide between a finished flyer with z and going on with it: what one expects to gain below z is just what the work costs, `E[max(0, z - PL afterwards)] = cost`. ('Pandora's problem', Weitzman 1979: always taking the option with the lowest z
is the best that one can do if the chances are right and the options have nothing to do with each other.) One number for flyers, graphs and lego, for any speed, with no goal in it. Results count as whole push limits. The only setting is the price of time, in PL per hour.

**The chances:** every block that is too heavy goes away with its own chance, `1 - exp(-rate x work)`. So a PL of g is reached with the product over all blocks above g. The rate is not known: it is learned from what has happened, first to this flyer, then to others of its graph, then to all graphs. Work without
success lowers it for the flyer and a little for its relatives. (Checked before: `../joined_engines_20261225/block_chances.py`.)

**Lego:** a gap and a plug have a score only together. A connection costs: a new partner, a fixed price if it has to reach back at all, a little per block. A plug far back is worth much, as it can serve everything ahead of it; one far ahead hardly anything. A plug is worth what the best score gains by having it.

**Success** is a lower PL in the same time against the old ways, over many races at several speeds, on graphs that nothing was chosen with. `record.py` writes down what building and polishing do to many flyers; `race.py` replays races from that.

Out of bounds: pieces cut from bank flyers (the user's veto). The bank graphs in `record.py` are only a track to race on.
"""

**Later, from the user (20:50):** pieces of any size with the same rules, also a chain at the end or one segment. Power as a third kind of connection beside pushes and pulls (a piston needs power at a tick, a segment can give it): it hardly reaches, so pieces have to know their blocks for that. Steps
with pieces only change what is around the connection: a way to very large graphs.

## First results (21:15 to 21:35)

- **A made-up world** where the chances are as assumed (`out/fake`, 20 graphs, 32 races of 600 s): 0.59 +- 0.15 PL lighter than the factory with `worth` after 75 s, 0.50 +- 0.14 after 150 s, 0.2 after 300 s, equal at 600 s, when all are at the floor. The price of time (1, 5 or 20 PL per hour) hardly matters.
- **Real recordings, first track** (`steps.jsonl`, 16 graphs, builds of 40,000 steps per 10 segments, polishing 4, 12, 36 s): no difference after 200 s, a little behind before (0.2 PL). The track was too easy: only building, never polishing, was as good as anything. Second track: rough builds (2,000 steps), polishing 1, 3, 9, 27 s, 19 graphs (`rough.jsonl`).
- **How much builds differ** (`spread.py`, 50 graphs, 698 builds): sd 0.43 PL within a graph. 1 PL away from a build that was seen comes about a tenth as often as just like it; with that the chance of a new best is right (said 4 and 6 %, came 6 and 3 % after 3 and 6 builds). Before, the score thought that nothing
  lighter than what was seen could come: wrong, as the pulling flyer showed (12, 13, 13, 14 and then 11).
- **Miracles** (`trace.py`, one race step by step): with one chance for every block however deep, a PL12 flyer at 3 bps was worth 8.2, and graphs whose flyers were all stuck only counted as slow. Now every graph has a second unknown beside its rate: **a floor**, a PL that none of its flyers gets below, learned in
  the same way from all its flyers. First track after that, 48 races, against the factory with `worth`: +0.08 +- 0.07 after 25 s, 0.02 +- 0.06, 0.00, -0.02 +- 0.02 after 200 s with 5 PL per hour (before: +0.34, +0.28, +0.22, -0.03). 1 PL per hour is too low a price: it thinks too long about long shots (+0.27 at 100 s).

## Second track: a small win (22:15)

`track2.jsonl`: 19 graphs from 2.5 to 3.75 bps, 220 flyers from rough builds (2,000 steps per 10 segments), each polished for 1, 3, 9 and 27 s. 96 races of 150 s, the chances learned from the other speeds only. Against the factory with `worth`, in PL:

| | 19 s | 38 s | 75 s | 150 s |
| --- | --- | --- | --- | --- |
| only build | +0.71 +- 0.09 | +0.84 | +0.85 | +0.86 +- 0.11 |
| factory, PL then all | -0.04 | -0.03 | -0.02 | -0.03 +- 0.02 |
| score, 5 PL per hour | -0.02 +- 0.06 | -0.03 +- 0.04 | -0.03 +- 0.03 | **-0.16 +- 0.04** |
| score, 20 PL per hour | -0.07 +- 0.06 | -0.06 +- 0.03 | -0.02 +- 0.03 | **-0.16 +- 0.04** |

Nearly all of it at 3.75 bps, where long polishing pays; at the other speeds a draw, never worse at the end. With one to four graphs every sensible way finds the same PL within a minute or two, so choosing better is not what holds things up there; better options are. It should count when there are hundreds of
graphs and most are bad, as with lego: `campaign.py`. 20 PL per hour is a good price of time.

## Hundreds of graphs at once: `campaign.py` (22:25)

All graphs with one connection that `lego.py` makes from some engines, and the engines themselves, against each other and against polishing every flyer so far. For a graph that was never built the estimate counts, with its usual error (508 graphs: 0 PL too low in 18 %, 1 in 35 %, 2 in 22 %, 3 in 10 %, too high in
9 %), and every family learns its own error while it goes on. First run, 704 graphs of two engines, 4 minutes: 40 flyers of 12 graphs, half of them of the engines themselves; best `15 15 15 14 14 13` (6 segments, worth 14.53).

## What counts is below the best flyer (23:20 to 00:30)

- **The first long campaign failed** (3,008 graphs of four engines, 45 minutes): 2,051 of 2,260 steps were 4 s of polishing for the same stuck flyers, 14 graphs were tried. The score took 'certainly PL15 again' for worth 15.02, but another PL15 is worth nothing when there is one. So the score is now **the PL per second that an
  option is expected to gain below the best flyer so far**. No price of time any more. In the races as good as before (-0.15 +- 0.03 after 150 s).
- It then expected 20 PL per hour from building the same engines on and on. Now a build that is not below the lightest of its graph says a little for a floor there, and graphs learn from each other: if M graphs were tried well and none got below the best PL, the chance that the next one can is about 1 in M + 2.
- **After that, 55 minutes: 149 graphs, 15 of them at PL15**, 130 at PL16. No PL14. Best: the engine of eight segments 14.31 (`15 15 14 14 13 13 13 10`), `eight gives eight: 5 for 2>4, 4 ticks` 14.44 (`15 15 14 14 14 14 13 ..`, 16 segments, 64 flyers).
