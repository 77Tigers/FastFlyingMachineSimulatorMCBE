# Exactly one of two stickies, by chunk order (2026-12-31)

The user's trick from 2.5 bps flyers, as I understand it (still to be confirmed by the user): two stickies in two chunks (a z border between them), exactly one extends, the other is dragged along.

- Chunk 1: sticky S1 and the pusher of the segment that carries S2. Chunk 2: sticky S2 and the pusher of the segment that carries S1. All four have power in the same tick.
- Chunk 1 first: S1 extends, S2 is carried off before its turn; then S1's segment moves and leaves S1 behind. Chunk 2 first: the mirror image.
- Works in every order of chunks and of pistons within a chunk. Without the border it works half of the time.
- Each sticky and the pusher in its chunk must have the same x, else an x border comes between them once in 16 blocks and it fails half of the time there.

`demo.rs` counts it for all 256 places of the borders, 1000 seeds each (`result.txt`); `one_of_two.flyer` is the setup (not a flyer that flies).

Angry pistons: fire without power only when moved over a chunk border and only if the mover's chunk goes first, so half of the time with two chunks. Not reliable by itself.
