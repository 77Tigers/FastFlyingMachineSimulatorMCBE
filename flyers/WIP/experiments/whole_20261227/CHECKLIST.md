# Session of 2026-12-27, 21:30 to 24:00: N3 at PL9 or N4 at PL13
Goal: a whole flyer, 80 of 80 cases. Rules: CLAUDE.md. N4 first (8 blocks too many for PL13), N3 is 13 too many for PL9.

| step | state |
|---|---|
| change single arrows of our best flyers while the blocks stay, climb from there (N4, N3) | open |
| tubes and short pulled backs at N3 and N4 | later |
| hub inside the ring at N4 | later |
| notes, bank, commit | later |

Log:
- 21:33 evolve.py (graph and blocks in turns) on N4 from five of our own flyers, 40 min, out/evolve_n4
- 21:35 N4: 8 -> 7 too many for PL13 after 4 minutes, with 24 segments (graph and blocks in turns). Started the same at N3, out/evolve_n3
- 21:39 bug in evolve.py: ten steps shared one file name, so flyers could be mixed up (out/evolve_n?_mixed). Fixed, started again. The flyer with 24 segments was checked: 80 of 80, 7 too many for PL13
