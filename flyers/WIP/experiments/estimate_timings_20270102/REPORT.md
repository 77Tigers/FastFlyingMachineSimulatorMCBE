# One estimate for all timings, and a search that uses it

Report for Ruben, 2 January 2027. The question: can the estimate say how light a graph gets at any timing, not only at mmmmww? Letters: m is a move (2 rt), w a wait of 2 rt, v one of 1 rt. "4/13" is 4 moves in 13 rt. The level is the PL with a fraction: 14.0 is a PL14 flyer that is full everywhere, 13.5 one that is halfway to PL13.

## The short answer

1. **Yes, it now works for all timings.** On timings that it was never fitted to, the link between estimate and real builds went from 0.01 to 0.49 (1 is perfect, about 0.88 is the most that anything can reach, as the same graph differs from build to build). At mmmmww it did not get worse.
2. **Searches from nothing end about 1 PL lighter at 4/13** in the same time. At the three other timings that I tried the gain is small or none.
3. **No new record.** PL14 stands at 3.08 bps, 8 blocks too many for PL13. Searches that begin with the record only hang light segments in front of it.

## What the estimate did not know

- **Power through the glue of another segment.** An observer or lightning rod that faces the glue of a neighbour powers a piston just for the moment when that is there. With spare ticks graphs need this a lot. Without it the estimate found no timing for half of the graphs at 3/13.
- **Pistons that fire twice in a cycle.** At 7/22 (N3.5) nearly every graph that works had "no timing".
- **Only pistons that fire at the same tick, or in turns, share a power block.** With spare ticks fewer do.

Two numbers became one: `expected`, the PL that a usual build gets, with a fraction. It is off by 1.2 PL (it was 1.8).

## What the search does now

- **It walks on paper first.** From a graph to a changed one, mostly to lighter ones, thousands of them in two minutes. That ends 3 to 5 PL below random designs, and only those graphs get built.
- **The builders stay open and share their planning.** At 4/13 a short build took 15 to 60 seconds, nearly all of it planning. Now it takes 4 to 8.

Old and new search side by side, each from nothing, with six threads each and the same time:

| timing | bps | old search | new search |
| --- | --- | --- | --- |
| 3/11 | 2.73 | 11.8 | **11.0** |
| 4/13 | 3.08 | 17.5 | **14.8** |
| 4/14 | 2.86 | 15.8 | **15.5** |
| 5/16 | 3.13 | **19.7** | 19.9 |

![Old and new search from nothing](chart_search.png)

The blue lines begin late because the first quarter of the time goes into walks on paper.

One run each, and two runs of the same search can differ by 2 PL, so the step at 4/13 looks larger here than it is. All runs of the night from nothing at 4/13, 15 to 20 minutes each:

- old search: 15.8, 16.5, 17.5
- new search, all versions of the night: 14.8, 14.8, 14.9, 15.0, 15.5, 15.8, 15.9, 16.7, 17.8 (the very first version), and 17.8 after only 8 minutes

So about 1 PL lighter in the middle, and the best ones come close to the record, which took hours.

## Your question about backs

"Two chains that start 1 rt apart": **all 156 graphs at 4/13 that ever gave PL15 or less have exactly that at their first fork**, whoever found them. Nobody asked for it, the searches end there by themselves. And 108 of them have four segments in a row that each pull the one behind twice. Longer rows of double pulls never got light.

A closed loop of 13 equal segments that push twice and pull twice (mmmvmww) needs PL15 on paper. In an open chain the same segment weighs only 12, so closing the loop costs 3.

## Where I was wrong

- I first gave segments with several pulls a bonus. That came from random graphs and is not true for good flyers. It is out.
- My first search with the new estimate was worse than the old one (17.80 against 16.50): it took three times as long per graph. That is repaired.
- At 04:10 I ran a job outside the memory box, and the laptop ran out of memory for a moment. Only my own jobs were hit, as far as I can see.

## What the numbers say about PL12 above 3 bps

The estimate says that the number of moves decides nearly everything: about 5 PL per move. A spare tick is worth 1.3 PL from 4/12 to 4/13, and then nothing more at 4/14. So **above 3 bps 4/13 is the only timing with a chance for PL12**, and the lightest graphs on paper there say about 15. The record itself is expected at 15.5 and was built at 13.9. PL12 needs something that the estimate does not know: another kind of back or another trick, not more searching of the same kind.

## Still open

- **Some good graphs are 3 PL lighter than the estimate says.** Two that it puts at 17.5 and 17.7 came out at 14.8 and 14.9, twice, in long builds from nothing. The estimate gives the segments at the back and the ones in the chains too much glue and strain, but every simple change of the formula that I tried ranks the other graphs worse. A search that trusts the estimate passes such graphs by, so this is the most useful thing to find out next.
- **Nearly PL14 without any help from the record.** The search from nothing that ended at 14.8 got 13 minutes more: PL15 with 3 blocks too many for PL14 and 11 for PL13 (the record: 8 for PL13). It found two backs like that: one is the back of the PL14 record, found again by itself (`sixteen_segments_308`), the other one is new (`eleven_segments_other_back_308`). Long builds of six other new backs gave 14.83 at best; one of those is in the bank too, `thirteen_segments_308`.
- Two speeds got their first flyer: 2.86 bps at PL16 and 3.13 bps at PL20.
- An estimate for very long words (100 moves) can take all memory. Nothing we search does that, but it has to be repaired.
- Everything is on the branch `estimate-timings`, not in master.
