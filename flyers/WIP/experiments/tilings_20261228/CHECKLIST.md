# Night of 28 December (until 13:00). Goals of the user
1. Finish the tools (group move, old blocks in breed.py, fullscreen bar).
2. Tilings: understand them, lowest PL for many mixtures of pushes and pulls, at 2.5, 3 and 3.33 bps; what neighbours can do for each other.
3. As MANY weird ideas for PL13 at 3.33 bps as possible, with what the tilings teach. Not more of the same.

- [x] tools: `shift`, old blocks in breed.py, full screen: tested, notes, pushed (41d62d72)
- [x] tilings of one segment, exact (`graph-construct tile`): N2, N3 all mixtures, N4 0 to 2 pulls; 3 and 4 pulls only from below
- [ ] open: tubes (bundles of turned chains) at N4, `tubes.sh` runs
- [ ] tilings of two segments per box
- [x] pictures of the best tilings (`out/tiles.png`)
- [ ] weird ideas for PL13, table in ../weird_20261228/NOTES.md. Open row: one search per kind of bridge (`one_way.py`), and roots that push little (`light_root.py`)
- [ ] RESEARCH_LOG, TO_APPLY, bank, memory; report at 13:00

## Log
05:31 tiles exact; twins found; exact_layout.py keeps symmetries with a shift in time
06:33 found why N4 is hard: half of the start times is missing; two halves need a bridge or a second root (classes.py)
