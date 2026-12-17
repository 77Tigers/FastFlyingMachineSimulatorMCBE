# Thoughts on your three points (Dec 16, 09:20)

Order of work: PL6 at 2.5 bps (a search is running now), lightning rods, the orderings, the Improve button.
I expect most from the rods, so they go before the button.

## Lightning rods: yes, your friend is right
- In the simulator a rod does everything a redstone block does, and it also powers the block it points at. So glue with a rod
  on it powers every piston beside that glue.
- Why that can save blocks: now a piston needs glue to carry it **and** a power block next to it, two different places. With a
  rod, the glue that carries it also powers it. The rod can sit on any other side of that glue, out of the way. One such piece
  of glue can serve several pistons.
- Sticky pistons: the block in front of a piston never powers it, so glue that gets pulled cannot also be the power. But the
  glue that **carries** the sticky piston can, and that is what helps.
- Cost: a rod weighs the same as a redstone block. Danger: powered glue also powers pistons that should not fire then. The
  tables already check that, because observers through glue work the same way.
- The constructor reads rods in existing flyers, but never places any. It has to learn one new kind of power: "glue that is
  always on". That is small, because it can already do "glue that an observer turns on for a moment".
- It could be what PL6 needs: the best so far at 2.5 bps has one segment at 7 and eight at 6 or less.
- The PL estimate must learn it too, if it turns out to save blocks.

## Orderings: good idea, with one addition
- The order of the nodes only changes which random numbers are used. So other orderings do the same as other seeds, and the
  spread between them shows how far one run is from what the constructor can do.
- The spread alone does not say **what** it misses. So I will take a graph where the orderings differ by 2 or more, put the best
  and the worst flyer side by side and count glue, power, pistons and shared power per segment. What the best one has and the
  worst one lacks is the optimisation to teach it.
- It has a blind spot: something that no ordering ever finds (like rods) does not show up. For that the bank flyers are the
  better teacher: built again from only their words, the 20-segment PL15 one comes out at PL22.
- Agreed that less spread is no goal. I only look at the best result and at the average.
- CPU: 3 or 4 graphs, 8 orderings each, about 2 s per build. One or two minutes in all.

## Improve button
- Press Build, then Improve as often as you like. Every press goes on from the flyer on screen with new random numbers, and
  keeps the lightest one, so it never gets worse.
- If you changed the graph in between: segments that still move the same keep their blocks, the others are built again. That
  works since this morning, and gives far better flyers than starting over: a changed 3 bps PL11 flyer came back at PL12 in
  4 seconds, while even the unchanged one only gets to PL13 from scratch.
- It should also accept a flyer that you load from a file, so you can draw a graph, build something by hand, and let it polish that.
- On the website one press takes 5-10 s, because the browser version uses one processor core instead of 8.

## What else came out this morning
- The bank flyers built again from only their words: two-segment 2.5 bps ones go from PL9-20 to **PL8-9**, small 3.33 bps rings
  from PL19-57 to **PL17-20**, 3 bps ones with 5 segments from PL18-19 to **PL13**. Weak spot: 18 or more segments.
- 3.57 bps now at PL23 with 6 segments (the same PL as the bank).
- These are constructor results, checked with 8 runs in the simulator, not with the 80 cases of the bank.
