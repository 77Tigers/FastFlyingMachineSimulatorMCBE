# Night of 28 December (until 13:00). Goals of the user
1. Finish the tools (group move, old blocks in breed.py, fullscreen bar).
2. Tilings: understand them, lowest PL for many mixtures of pushes and pulls, at 2.5, 3 and 3.33 bps; what neighbours can do for each other.
3. As MANY weird ideas for PL13 at 3.33 bps as possible, with what the tilings teach. Not more of the same.

- [x] tools: `shift`, old blocks in breed.py, full screen: tested, notes, pushed (41d62d72)
- [x] tilings of one segment, exact (`graph-construct tile`): N2, N3 all mixtures, N4 0 to 2 pulls; 3 and 4 pulls only from below
- [x] tubes at N4: 11 or more with 2 pulls, the others not asked; wall at N4: PL10; N5: PL13 with 1 pull
- [ ] tilings of two segments per box: not done
- [x] pictures of the best tilings (`out/tiles.png`)
- [x] weird ideas for PL13, table in ../weird_20261228/NOTES.md: nothing below the record; new kinds of backs at 14.5 to 14.75
- [x] RESEARCH_LOG, TO_APPLY, bank (4 flyers), memory
- [x] report at 13:00

## Log
05:31 tiles exact; twins found; exact_layout.py keeps symmetries with a shift in time
06:33 found why N4 is hard: half of the start times is missing; two halves need a bridge or a second root (classes.py)
07:08 one_half.py: a new kind of back (root with an odd word, one half, no bridge): PL15 with 4 at 15 in ten minutes from nothing
07:35 graphs.Space.dress lets left over moves be pushed too; race against the old one runs
09:36 N3 kinds of backs run (islands3.txt); half family at 14.67, proof by the solver that its shape is done; battery, fork: no help
10:05 copies of one tree are in tools/graphs.py (branch in the worktree), race against the version before
11:17 second race with copies only at different times; twins of 14 at 14.75, solver proves the core as it is
12:15 database had left out all logs of breed.py (70,000 builds): repaired, claims checked again
