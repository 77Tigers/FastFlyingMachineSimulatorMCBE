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
Checked: 16 x positions, 5 seeds each, 10,000 ticks: always back in exactly the same shape after 8 ticks. PL10 fails. Any other z position fails in the first round (`flyer.rs` prints all). So it cannot pass the 80 cases of the bank, which move z too.
Not optimised: loads 11 (tick 0), 10 or 11 (tick 2), 8 (tick 4), 11 (tick 6).
The builder cannot make it: it wants every piston to do the same in every order.
