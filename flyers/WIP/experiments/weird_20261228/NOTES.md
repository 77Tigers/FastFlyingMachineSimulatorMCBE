# Weird ideas for PL13 at 3.33 bps (28 December 2026)

The user: "try as MANY weird ideas as possible for PL13. More of what we have won't work, or at least not without a 'weird' catalyst." The lightest flyers so far are at PL14 with 7 blocks too many for PL13 (21 to 24 segments, one root).

## What came out of each idea

| idea | came from | result |
| --- | --- | --- |
| **Twins**: two equal ladders, half a turn around each other and half a cycle apart. A ladder has only every second start time, the other one has the rest, so both roots get all four pullers near by | tilings (neighbours), the user's two roots | **works very well for its size**: 12 segments at PL15 in seconds, see below |
| Four ladders around the axis, quarter turns, 6 ticks apart (`helix.py --strands 4`) | the same | PL16 with 20 segments (15.75), 18 graphs |
| Graphs without any strain (`natural.py`) | the places of the copies in tilings | they exist, the smallest has 28 segments at N4, but PL25: every segment has far too many partners |
| Chains with 2 pushes and 2 pulls between twins, so that the back does not have to give more moves than it gets (`helix.py --more`) | the tiling with 2 pulls is at PL10 too, and the counting law | 14.9 to 19 after 12,000 steps, plain ladders 14.75 (I first wrote "16 to 19": wrong, the log has 14.90 for two ladders of 6 with 2 pulls from segment 2 to 5). See [the smallest back](../clumps_20261228/NOTES.md) |
| One heavy segment of the record with glazed terracotta, or with power through glue of others (`catalyst.py`) | odd blocks as a catalyst | proof that none of the nine tried can be at 13 with blocks at most 1 from where they are |
| First the best graph by the estimate alone, thousands of changes, then build (`anneal.py`) | | burden 20.6 to 20.9 is easy to reach (records 20.5 to 20.7), but the flyers are at 15.8 to 17.8: down there the estimate does not say any more which graph is light |
| Only pulls | the user's holy grail | the tilings say no: 13 or more, even without back and front |
| Pistons that fire more often than once in 12 ticks (long cycles) | arithmetic | no: a piston needs 4 ticks to fire and 2 per move, so per 12 ticks at this speed exactly one shot. 4 pistons per segment is the least at 3.33 bps whatever the cycle: 2f / (1 - f), where f is the part of the time that it moves |

More of them (morning of the 28th):

| idea | came from | result |
| --- | --- | --- |
| Six strands around each other, 2 ticks apart | twins | 18.75 |
| Twins that evolve (`copies.py --onward`, 1948 builds), also with the symmetry broken (`--plain`, 1533 builds) | | 12 to 28 segments, always four segments at 15. The solver does not bring the 12 segments lower either |
| Long twins, 14 and 16 segments (`helix.py --long 7,8`) | | 14.75, like the short ones |
| 3, 4 or 6 copies of a unit (`copies.py --copies`) | | 14.8 at best |
| Two copies of the record next to each other, that then give each other start times (`double.py`) | the user's "copies that support each other" | 40 to 44 segments: 14.88 after short builds, stopped: no lighter than one of them, and four times as slow to build |
| A closed ring in which everybody is pushed from behind and pulled from the front (`ring.py`) | | 16.9 with 12 segments, up to 20 |
| A ring of 3 or 6 at the back, all of them pulled 1 to 3 times by ladders in front (`stack.py`, 189 graphs) | in tilings a loop segment that is pulled twice is 1 lighter | 16.5 |
| Only roles that were at 13 before (`anneal.py --limit 13`) | table of roles | 16.8 to 20: a role says little, its neighbours decide |

## Half of the start times is missing (`classes.py`)
![clocks](clocks.png)

A segment that is pushed for all its moves starts 4 ticks before its pusher. At N3 and N5 (cycles of 10 and 14 ticks) a chain of such pushes comes along all start times. **At N2 and N4 (8 and 12 ticks) it only ever gets every second one.** But a root wants a
puller for each of its moves, and those have to start 2, 4, 6 and 8 ticks after it: half of them are of the other half. So an N4 flyer needs one of two things:
- a **bridge**: a segment that does not make its moves in a row and stands between the halves. Nearly every graph up to PL16 with a single root has exactly one bridge;
- or a **second root** in the other half: the twins.

What kind of bridge (moves that it is pushed + pushes that it gives), lightest flyer of each kind (with the full database): 2+2 13.86, 3+2 14.0, 1+2 14.0, two roots 14.5, one half 14.67, 4+3, 3+3 and 2+1 14.8, no root but a push loop 14.5.
Nearly all flyers at PL14 are of the first two kinds, and nearly all searches ran there. `one_way.py` keeps a search to one kind.

### The third way: only one half, and no loop (`one_half.py`)
Neither a bridge nor a second root, found by asking which words could do with one half. **The root does not make its moves in a row** (.1.111, "m.mmm."): three of its pullers are then of the same half, the first three segments of the chain, right in front of it. For the fourth
pull, and for the first move of segment 1, one odd segment Q (111.1.) is enough. Q stands beside the chain: segment 3 pushes it three times, segment 1 once. So the root and all its pullers are 0, 1, 2, 3 and Q, and nobody reaches back more than three segments.
None of the builds up to PL15 in the database was of this kind before, and 7 up to PL16 (114,000 builds, see the end). Six segments fly at PL17 at the first try. The search from there (`one_way.py "(1, 1, None)"`, 6 jobs): PL16 after 1 minute, **PL15 with 5 segments at 15 (17 segments) after 6 minutes**, 405 builds.
In 50 more minutes with 9 jobs it stayed at 14.75, always the same four: the root and the three segments in front of it. The solver found nothing lighter around them either (two of them free at a time, 25 minutes: 3 blocks too many or more is proven for most pairs).

**Applied: designs can be of this kind now.** `Space.dress` in [graphs.py](../../../../tools/graphs.py) only ever let a move that is left over be *pulled*. In Q one move is pushed by a second segment, so this kind could not come up: 0 of 20,000 designs. Now a second pusher is allowed.
`race.sh`, `breed.py` from nothing, 4 jobs, 8 minutes, old and new side by side:

| | seed 1 old | new | seed 2 old | new |
| --- | --- | --- | --- | --- |
| N4 | 16.83 | **15.00** | 15.83 | 15.80 |
| N3 | 10.83 | 10.83 | 10.83 | 11.00 |
| N5 | 20.00 | 20.00 | 20.50 | **19.97** |

### Other kinds of backs (`kinds.py`, `islands.sh`)
The new designs have 451 kinds of backs at N4. The best eight, six minutes each with 4 jobs, each search kept to its kind:

| odd segments (pushed + pushes) | level |
| --- | --- |
| 4+0 4+3 | **15.0** with 16 and 17 segments |
| 3+3 4+5 | 15.75 |
| 4+0 4+3 4+3 | 15.86 with 10 segments |
| 3+3 4+0; 0+5 3+3 4+0; 0+3 4+0 4+3 | 16.0 |
| 4+0 4+6 | 16.5 |

In the 4+0 4+3 flyer the other half of the start times does nothing: nobody needs that chain. Without it (`cut.py`) it is a plain root with **two odd leaves**, again only one half, 8 segments and a ladder, with the least burden of all graphs so far (20.4, records 20.5).

### Twins again
- `odd_twins.py`: twins whose roots have the odd word, so that the other twin gives what Q gave: 15.5 with 12 to 16 segments.
- `copies.py` from there drew a design with **roots that pull each other**: root pulled by its segments 1 and 2, and by the other root and its segment 1. PL15 (14.83) at the first build of 12,000 steps, then 14.75 with 22 segments.

### What the four heavy segments are heavy from (`off.sh`)
The solver may leave out one rule at a time, with two of the four heavy segments free, the rest as it is. Without the need for power they lose 3 or 4 blocks each. Without the rule that a segment has to be in one piece the root loses 5 and segment 3 loses 5. Everything else saves 1 at most.
So a heavy segment is heavy from connecting glue and from redstone. In the tilings a segment with four pistons needs one redstone block in all, as neighbours share it.
- **A battery** (`battery.py`): one more segment beside them that light segments pull along and that only brings redstone. It does not pay: 15.75 at best against 14.75 without it (429 tries), at the record's graphs 14.5 against 13.9 (127 tries). It is a second root, with four more pistons and pullers that reach far back.

### More with one half
- 577 steps of `evolve.py`, 40 more minutes of `one_way.py` and plain repeats of 4,000 steps: 14.67 (19 segments, only the root and segments 2 and 3 at 15). The solver, with two or three of them free: proof for each set that it cannot be lighter with blocks up to 2 from where they are. So this shape of the core is as light as it gets there.
- **Two chains in front of the root** (`one_half_fork.py`), so that segments 1 to 3 share their jobs: all 236 ways, 15.67 with 12 segments. No better.

**A mistake of mine:** `pool_run` got only the light builds of all logs as a start. From those the score learned that more steps do not help, and it did 742 builds of 12,000 steps out of 761. `half4` had a bit of the same. A start log has to be whole; `breed.py` says so now. `pool_run2` is the same with whole logs.

### Applied: equal copies in `breed.py`
`race_twins.sh`: `copies.py` (only equal copies) against `breed.py`, 4 jobs, 8 minutes, from nothing: N4 14.75 against 16.67 and 14.83 against 15.88. N2 7.50 against 6.50 and 7.75 against 6.50, as the lightest there have only 3 segments.
So now half of the designs in `Space.design` are 2, 3 or more equal copies of one tree, any number and any shift that closes, and `Space.child` changes them alike (tests/test_graphs.py). `race.sh`, before and after:

| 4 jobs, 8 minutes | seed 1 before | after | seed 2 before | after |
| --- | --- | --- | --- | --- |
| N4 | 16.00 | **14.88** | 16.00 | **15.50** |
| N5 | 19.75 | 19.83 | 19.80 | 19.75 |
| N3 | 10.83 | 10.89 | 11.00 | 11.50 |
| N2 | 6.67 | 7.00 | 6.50 | 6.50 |

At N3 and N5 one tree has all start times, and copies *at the same time* gave nothing but twice as much to build. So now copies are always at different times (then N3 and N5 mostly get single trees), and once more with other seeds:

| N4, from nothing | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| before | 16.00 | 16.00 | **15.00** | 15.67 | 16.00 | 15.75 | **14.83** | **15.00** | 15.50 | 15.00 |
| after | **14.88** | **15.50** | 15.50 | **14.80** | **15.50** | **15.50** | 15.50 | 15.50 | **15.00** | **14.75** |

Better in 7 of 10, but the middle one only goes from 15.6 to 15.5. So it is a small gain, much less than the first two races promised. (1 and 2 still had copies at the same time. 3 to 8 ran with too much else on the computer, 20 builds instead of 60. 9 and 10 had 7 jobs and 10 minutes, alone.) N2 with seed 3: 6.50 both; N3 with seed 3: 11.50 both.

With `pool_run2` a design from nothing was at 14.88 after its first 12,000 steps: twins of 14, root pulled by its own 1 and 2 and by 1 and 3 of the other one. After more steps 14.75: only the root and segment 2 of each twin at 15. The solver uses the symmetry: with root, segments 1 and 2 free at the same time it needed 81 seconds to prove that nothing is lighter with blocks up to 2 away.

### Twins with one segment at 15 each (12:24)
`breed.py` with the new copies, from whole logs, 14 jobs: after 5 minutes twins of 14 at **14.50**, only the two roots at 15, everything else at 14 or less (108,000 steps). The root is pulled by its own segments 1 and 2 and by 1 and 3 of the other twin. The solver proves that these blocks cannot become PL14 nearby: not with the root and all its pullers free (up to 2 away), nor with six segments of each twin free (up to 1 away).
`many.py` builds the same graph again and again, to see how rare that is: 67 builds of 108,000 steps, the lightest 14.75 (8 times), none at 14.50 again.

## The database was not complete (found at 12:15)
`flyers/data/builds.py` left out every log in which `graph` is only a name, and that is what `breed.py` writes: **70,000 of 114,000 builds were missing, without any word of it** (it said "left out", and I did not look). Repaired, with a test, and all logs of all experiments are in now.
What I had said from the smaller one, checked again:
- "Nobody ever built a flyer with one half": still true up to PL15.
- "A root that gives push 3 was never below 14 at 3.33 bps": **wrong**. It was 13 once (in a flyer with 21 segments, 14.75). So such a root is rare, but not impossible.
- The table of the kinds of backs above has the new numbers.
- `roles.py`, `role_test.py` and the burden were compared on the smaller database; not repeated.
