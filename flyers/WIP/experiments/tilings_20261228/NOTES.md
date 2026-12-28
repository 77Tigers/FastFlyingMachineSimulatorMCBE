# Tilings: how light can a segment be when copies of it fill all of space? (28 December 2026)

One segment with its pistons goes into a box, and copies of that box fill all of 3D space. Copies may do the same some ticks later. Any copy may push, pull or power any other one. This is the lightest that any endless flyer of
equal segments can be: there is no back, no front and no side, only neighbours.

**The tool:** `graph-construct tile WORD --blocks N --pl N` ([tiles.rs](../../../../tools/src/construct/tiles.rs), [TOOLS.md](../../../../docs/TOOLS.md)). It does not try places at random as the solver scripts `any.py` and `two.py` in this folder did. At a low PL a segment has
only a few blocks of its own, so it takes all shapes, and for each of them all pistons that fit; each piston says where the copy that brings it has to stand, and those steps are the tiling. So "none" means that there is none.
Checked: the old rules of the builder, which know nothing about tilings, accept the middle segment of a finite piece and find the same load (a Rust test).

## The lowest PL per mixture

All copies turned the same way, mmww, mmmww, mmmmww. Every number is exact: one PL lower was tried with all shapes and there is nothing.

| pulls (the other moves are pushes) | 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- |
| N2 (2.5 bps) | 5 | **4** | 7 | | |
| N3 (3 bps) | 8 | **7** | 8 | 11 | |
| N4 (3.33 bps) | 10 | 10 | 10 | 12 or more | 13 or more |

`picture.py` draws them (`out/tiles.png`). What one sees:

- **Mixing helps, only pulling is terrible.** One pull is the best or as good as the best everywhere. With only pulls it is 3 to 4 PL worse, because a sticky piston that has just pulled still touches the segment, which then carries it along
  for the rest of its moves. So the "holy grail", flyers of nothing but pulls, starts at PL7, 11 and 13 even without a back or a front.
- **Neighbours take 1 or 2 PL off.** The lightest endless *chain* (every copy one step further, nothing beside it) needs 6, 8 and 10 with pushes only ([chain_floor.py](../../../../tools/chain_floor.py)). At N2 it is 5 with neighbours: they power each other's pistons, so a segment needs less of its own.
- At N2 with one pull a segment is **one slime block and one redstone block**, plus two pistons: PL4.
- Turned and mirrored copies did not help where they were tried to the end (N2, N3 up to PL7), observers and lightning rods neither (N2).
