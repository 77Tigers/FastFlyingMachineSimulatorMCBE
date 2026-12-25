# Segments with two starts beside a mmmmww loop

2026-12-25. A = mmmmww, K = mmmwmw, G = mmwmmw, the number is how many slots of 2 ticks later. "Above 14" = all blocks above 14, summed over the segments. Errors are one standard error. Everything built from nothing
(`build.py`, graphs in `graphs.txt`, all tables in `results.txt`), 40,000 steps and 4 to 8 seeds unless it says otherwise. Nothing starts from the bank.

## Who can do what (paper: `jobs.py`, `pairs.py`)

- The theory holds: a redstone block of a K or G starts two turns per cycle, 4 ticks (K) or 6 ticks (G) apart. K0 fires slots 0 and 4, so it has the right phase for two of the three pulls of a loop of three.
- K gets three of its pushes from one segment, but its lone move from **another** one. mmmmww gets all four from one. G gets two from one segment and two from another, half a cycle apart, and in a loop A0 A2 A4 there is none half a cycle apart.
- G alone can push two A half a cycle apart all four times, and they push it twice each: the **hub** (`g1`: A0, A3, G1), a closed back of three segments.

## Against the same graph with mmmmww in that place

| Place of the segment with two starts | with it | with mmmmww | difference |
| --- | --- | --- | --- |
