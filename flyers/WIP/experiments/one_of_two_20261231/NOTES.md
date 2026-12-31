# Exactly one of two stickies, by chunk order (2026-12-31)

The user's trick from 2.5 bps flyers (confirmed by the user): two stickies in two chunks (a z border between them), exactly one extends, the other is dragged along.

- Chunk 1: sticky S1 and the pusher of the segment that carries S2. Chunk 2: sticky S2 and the pusher of the segment that carries S1. All four have power in the same tick.
- Chunk 1 first: S1 extends, S2 is carried off before its turn; then S1's segment moves and leaves S1 behind. Chunk 2 first: the mirror image.
- Works in every order of chunks and of pistons within a chunk. Without the border it works half of the time.
- Each sticky and the pusher in its chunk must have the same x, else an x border comes between them once in 16 blocks and it fails half of the time there.

`demo.rs` counts it for all 256 places of the borders, 1000 seeds each (`result.txt`); `one_of_two.flyer` is the setup (not a flyer that flies).

Angry pistons: fire without power only when moved over a chunk border and only if the mover's chunk goes first, so half of the time with two chunks. Not reliable by itself.

## A flyer with it: 2.5 bps at PL11, 30 blocks (`pair_2p5_pl11.flyer`, made by hand with `flyer.rs`)

Three segments: A and B in front, T behind them; 2 blocks per 8 ticks. Per round:

| tick | what |
|---|---|
| 0 | two pushers (power: redstone on A and B) push A and B; these carry both stickies |
| 2 | the observers on A and B pulse: two other pushers push A and B again, over the border; one sticky extends, the other is dragged along |
| 4 | the observers pulse again and only reach the dragged sticky: it extends one block further on. The first one pulls T |
| 6 | the second one pulls T again; T pushes everything along that stayed behind |

So both stickies are used in every round, only their roles are random. All roles are over by the end of the round.
Checked: 16 x positions, 5 seeds each, 10,000 ticks: always back in exactly the same shape after 8 ticks. PL10 fails. Any other z position fails in the first round (`flyer.rs` prints all), so where it is built along z matters. In the bank as `pl11/either_sticky_extends_2p5`.
Not optimised: loads 11 (tick 0), 9 or 10 (tick 2), 8 (tick 4), 11 (tick 6).
The builder cannot make it: it wants every piston to do the same in every order.

## 3.33 bps (on paper only)

An observer on a carrier pulses 2 ticks after each move, which in a run of moves is just when the carrier leaves again. So a sticky can only take power from its own carrier in a run if it may win or lose that race: that is what the pair is for. The race has to be at the last move of a run, then the dragged one fires in the wait after it.
mmwmmw fits: fronts move in slots 0, 1, 3, 4 and the back in 2, 3, 5, 0. One pair races in slot 1, another in slot 4. A sticky that fires in slot 1 is free in slot 3 and has to go along in 3, 4, 5, 0 (4 blocks: just enough); one that fires in slot 2 in 4, 5, 0 (3 blocks: just enough). In slots 4 and 5 the observer of the first pair is a block ahead of both, so it does not fire them. The pushers that work in slots 1 and 4 have the same times. About 12 pistons and 3 segments; not built, loads unknown.
