# Weird timings (1 January 2027, until 21:00)

Which timings above 3 bps can give light flyers, and what makes a timing light? Research, no record hunting. Approved by Ruben on 1 January, 13:35.

1. Save last night's work (tests, commit, push). Fix `check`, which rejects N3.5 flyers that pass 80/80.
2. Map all timings above 3 bps up to a cycle length: even and odd cycles, any split of the work, any number of pistons. Which pistons can fire twice or more, spare time, how many helpers fit.
3. Exact limit per timing: lightest small repeating pattern, back and front ignored (`graph-construct tile`, first made ready for pistons that fire more than once). Also at larger push limits. The normal 2.5, 3, 3.08 and 3.33 bps as a check.
4. What makes a timing light? Nice fractions, spare time, many rarely used pistons that share glue and power, extras spread over segments.
5. Bigger patterns of several different segments with the builder, for timings that differ a lot (double extras, funky shapes).
6. One or two whole flyers: what do the back and front add?
7. A nice report, as for a supervisor: ranking, findings, surprises, best bet for PL12 above 3 bps. Findings into the tools. Bank, test, push.
8. With time left: use what was learned.

Ideas of Ruben: an extra piston every 2nd cycle (N3.5); a segment that carries two extras for two other segments; every 5th; sums of fractions; the number of pistons may not matter if they fire rarely and share glue and power. One piston for two segments: no.

**Added by Ruben, 14:0x: predict the PL accurately from the moves and the cycle.** Exact limits per timing are the data; say beforehand what it predicts for timings that were not used to make it, then measure those. Say how far off it is. Separately: limit of a repeating pattern, and a whole flyer (records 6, 10, 15, 14 at 2.5, 3, 3.08, 3.33).

| what | state |
| --- | --- |
| 1-2 map of all rhythms (out/map.jsonl) | done |
| 3 exact limits, repeating middles | done |
| 4 what makes a timing light, all four-piston rhythms honestly (sweep2) | done |
| prediction: twelve new timings, predictor into tools/ | done |
| 5-6 whole flyers at equal time, smallest backs | done |
| 7 report, notes, bank, tests, push | done |
| 8 apply it: 3.08 bps near PL14 | open |

Found on the way (14:5x):
- A segment that is moved from outside could shove others along, and nobody counted that: mixed rhythms looked 1 to 4 PL too light. Closed in `Plan::with`; old measurements are in out/loophole/.
- WRONG, and repaired 15:0x: "3.33 bps: back alone 12, front alone 12". The segments that stood in for the front were put behind and pushed everything. Now they can only pull.
