# Weird ideas for PL13 at 3.33 bps (28 December 2026)

The user: "try as MANY weird ideas as possible for PL13. More of what we have won't work, or at least not without a 'weird' catalyst." The lightest flyers so far are at PL14 with 7 blocks too many for PL13 (21 to 24 segments, one root).

## What came out of each idea

| idea | came from | result |
| --- | --- | --- |
| **Twins**: two equal ladders, half a turn around each other and half a cycle apart. A ladder has only every second start time, the other one has the rest, so both roots get all four pullers near by | tilings (neighbours), the user's two roots | **works very well for its size**: 12 segments at PL15 in seconds, see below |
| Four ladders around the axis, quarter turns, 6 ticks apart (`helix.py --strands 4`) | the same | PL16 with 20 segments (15.75), 18 graphs |
| Graphs without any strain (`natural.py`) | the places of the copies in tilings | they exist, the smallest has 28 segments at N4, but PL25: every segment has far too many partners |
| Chains with 2 pushes and 2 pulls between twins, so that the back does not have to give more moves than it gets (`helix.py --more`) | the tiling with 2 pulls is at PL10 too, and the counting law | 16 to 19, worse than plain ladders. The mixture is light only with neighbours on many sides |
| One heavy segment of the record with glazed terracotta, or with power through glue of others (`catalyst.py`) | odd blocks as a catalyst | proof that none of the nine tried can be at 13 with blocks at most 1 from where they are |
| First the best graph by the estimate alone, thousands of changes, then build (`anneal.py`) | | burden 20.6 to 20.9 is easy to reach (records 20.5 to 20.7), but the flyers are at 15.8 to 17.8: down there the estimate does not say any more which graph is light |
| Only pulls | the user's holy grail | the tilings say no: 13 or more, even without back and front |
| Pistons that fire more often than once in 12 ticks (long cycles) | arithmetic | no: a piston needs 4 ticks to fire and 2 per move, so per 12 ticks at this speed exactly one shot. 4 pistons per segment is the least at 3.33 bps whatever the cycle: 2f / (1 - f), where f is the part of the time that it moves |
