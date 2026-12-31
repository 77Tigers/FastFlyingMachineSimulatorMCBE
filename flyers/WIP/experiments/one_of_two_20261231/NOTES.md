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

## General: teams without roles (`graph-construct team`, tools/src/construct/team.rs)

Any number of pistons between segments of which only the moves are known. It follows every state that the team can get into, in every order of updates. Found with it, each only as something that pistons can do, not as a flyer unless it says so:

- 2.5 bps: the pair above. **Flown: PL10, 26 blocks, 80 of 80** (`pair_2p5_pl10.flyer`, in the bank). PL9 does not exist in 4 x 4 lanes, 4 long, with single pistons besides the pair and at most weight 3 around each piston.
- Racing at two ticks of a round, and members that may sit out: 3.33 bps mmmmww, two stickies share one move, races in ticks 4 and 6.
- Not resetting every round: two stickies that fire in turns, each every other round (2.5 bps, no coin needed; at 3 and 3.33 bps with one). At 2.5 bps no flyer at PL11 has such a pair in 4 x 4 lanes, 4 long.
- Three and more: pushers that take turns by chance, 2 to 4 of them, as the builder has them. Over the border with a shared coin: nothing found, only little tried (weight 3).

What the model takes for granted: **every segment has one fixed timing.** Below is the exception that was tried by hand.
A mistake that was in it: a team could make a move that others were said to make too.

`fit.py` finds the blocks for it: a choice of teams that make every move once, and blocks that do in every state just what the teams need. Nothing in it knows about roles or pairs. It has no slick blocks, no power through glue of another segment, and nobody pushes two segments.

## Segments that swap roles

Two twins A and B: a coin decides which one moves early. If "right first" is the mirror image of "left first", only one of the two has to be solved (`race` in `fit.py`, `--first` of the command, `swap.py`).

With 2 moves per round the race cannot be on A and B themselves. A sticky that wins pulls the first move of its segment. The loser was dragged one block, so it can only pull the *second* move of its own, and somebody else makes the first. So the race is on other segments (F and its twin) and A and B get a pusher each, which makes the first move of one and the second one of the other.
`swap4.py`: at 1.66 bps with even ticks 9 timings let these four pistons live, for example F 0+8, T 2+10, A 2+4, B 4+6 (T: something else that takes along and gives power). There all 12 moves of the six segments can be made.

## Ideas for later

- Several races with one coin: the losers of both add up as they should, as whoever moves a segment is in one half, so it only drags losers of the other half and all in the same outcome. Counting the load per outcome only helps where either half may move it, or for losers dragged in later ticks.
- Two in each half that win or lose together: one race, two shots, but its carrier may have to drag two.
