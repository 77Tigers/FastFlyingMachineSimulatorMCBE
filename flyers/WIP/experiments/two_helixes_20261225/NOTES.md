# Several helixes around one ring, and chains that take over pushes (2026-12-25)

From the user's graph: a ring of 6 mmmmww that push each other, two chains, each pushed by one ring segment, each pulling half of the ring. With two pulls between segments that move at the same tick (`M<H`, `N<C`) no mmmmww timing exists; without them it built at PL16,
banked as `pl16/ring_of_6_with_two_pulling_chains_333`.

`share_pushes.py EXE STEPS SEEDS [NAME..]`, output in `results.txt`: 40,000 steps for 12 segments and in proportion, 8 seeds, `gc-crew5.exe`. The chains here have 4 segments and no idle ends. Load per ring segment and blocks above 14 per lap of three ring segments:

| Graph | ring | above 14 per lap |
| --- | --- | --- |
| single helix (ring of 3) | 17.00 +- 0.15 | 17.6 +- 0.9 |
| double (6, the user's) | 16.50 +- 0.17 | 14.8 +- 0.6 |
| triple (9) | 17.19 +- 0.10 | 17.5 +- 0.4 |
| quadruple (12) | 16.60 +- 0.09 | 14.8 +- 0.8 |

More helixes are the same thing again: each lap has its own chain, so nobody gets less work. Even numbers do half a block better; symmetry (a half turn) may be why, not tested.

## Can a chain take a push away from the ring?

In the double helix, chain segment k pushes the ring segment ahead once, in place of the ring segment that moves at the same tick as it:

| Who helps | ring | difference |
| --- | --- | --- |
| nobody | 16.50 +- 0.17 | |
| first chain segment | 17.17 +- 0.22 | +0.7 +- 0.3 |
| second | 18.60 +- 0.17 | +2.1 +- 0.2 |
| third (it would relieve the hub) | 18.73 +- 0.24 | +2.2 +- 0.3 |
| first and second | 18.75 +- 0.29 | +2.3 +- 0.3 |
| all three | 19.65 +- 0.37 | +3.2 +- 0.4 |

The same tick is not the same place (the user saw this first): the ring closes, so it has to reach back 7 per lap, while the chain runs on ahead, further with every segment. The estimate sees it too: the hub's helper makes its victims 6 long instead of 5. Only the first chain
segment stands beside its twin in the ring, and there the second partner costs more than the push saves.
