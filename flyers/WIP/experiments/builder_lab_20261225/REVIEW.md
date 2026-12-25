# Review of the builder, by reading only (2026-12-25)

Code: `tools/src/construct` at commit `6b3cbeec` (branch `builder-lab`); all line numbers are from there. Nothing was compiled, built or measured for this. Numbers with a source in brackets were measured by others.
"Hole" = the code shows it. "Idea" = I expect it to help, nobody knows.

**Read and not read.** Read: build.rs, all of build/ but the packing part of crew.rs, plan, schedule, estimate, ways, behaviours, physics, column, timing, loads, layout. Not read: browser.rs, export.rs, import.rs. Of the simulator only
the power stage (`src/sim.rs:825-880`). No bank flyer was opened, so I do not say how often a case is in one.

**What is known already, so that nobody does it again.** In a PL16 flyer from long searches one or two segments alone were already the best possible (GAPS row 10), and in 32 questions about flyers of 5000 steps no trick saved a block (`lab-tricks`). So a new change must touch three segments or more, or bring in
something that the solver did not have either. One trick alone never saved a block near a finished flyer. Expect little from each single item.

## 1. What it can not build or can not reach

### 1.1 Connecting glue is a wall, and only one segment at a time may move its glue

- `glue` (`build/squeeze.rs:157-173`) takes the connecting glue of **one** segment (and its images) away and connects it again. That of all others stays, and is in the way (`build/glue.rs:187-193`).
- `replace` (`squeeze.rs:131-139`) puts pistons back around the connecting glue of all segments that is still there (`build/place.rs:78, 120`).
- Glue as an estimate that is in nobody's way (`ghosts`, `build/points.rs:596`) is only used in the first round, from 10 segments on (`build/search.rs:10, 156-165`).
- Example: the back B goes around a connecting block of its pusher S, and S around one of B. Straight paths for both exist only if both let go at once. No change does that. `replace` does it only by luck, if all pistons that need this glue go out together.
- Does it cost blocks? It is where PL14 fails: 6 connecting blocks in the back, 4 to 5 in its pusher (NOTES of five directions, Q2).
- How: (a) small: `reglue` for 2 to 4 segments that are close. `join` takes a list already (`glue.rs:251`); only `bare` for each, then a random order. (b) medium: a squeezer that makes the segments around a place loose, replaces a few pistons with ghosts
  on, and connects with `route` (`points.rs:633`). All parts exist.
- Against it: better connecting was no gain in *starts* (point_layout/NOTES.md, section 5), and `glue` for one segment is worth only 0.07 +- 0.04 (`lab-when`). For several segments, late in a build, I found no test.

### 1.2 A redstone block never becomes a lightning rod, and which way a rod or an observer lies is luck

- In the simulator a rod powers its neighbours like a redstone block, and also through the solid block that it faces (`sim.rs:832`, `865`). `source_atoms` knows that (`build.rs:230`). So a rod in the place of a redstone block costs **0 blocks** and can
  fire more pistons.
- The builder has no such change. For a new piston it looks at what the sources power now (`place.rs:253`), and else pays for a new block (`place.rs:256`). A new rod needs a free cell beside the glue (`place.rs:357-360`), so it can not take the cell of the
  redstone block.
- Example: redstone of S beside glue g of S fires two pushers. A third piston is beside g. A rod that faces g would fire all three. The builder adds a block to S or to another one: just the kind of block that is one too many.
- The side of the glue on which a new rod or observer lies is the first free one of a random order (`place.rs:355-360`). It does not look which side would also power a neighbour, or hold a piston from behind.
- It can be reached today: all pistons of the redstone block go out, the rod comes first, on the right one of 6 sides. That is rare.
- How: in `place`, before new power is bought: can a redstone block of the same segment turn into a rod that faces glue beside the piston? One check with `allowed` for `Power` at that glue. And try all sides, best first. Small.
- Against it: the solver may place rods too (head of `exact_layout.py`), and with it one or two segments of finished flyers got no lighter. So this may only be faster, not lighter.

### 1.3 Observers can not power through a block that does not stick

- Pulsing power comes from an observer that faces the piston, or through *glue* (`column.rs:213`). The glue must not disturb the piston (`column.rs:246`, `463`). Smooth stone does the same without sticking: physics knows it (`physics.rs:100, 377`), `layout.rs:61`
  too, but no code of the builder ever makes `Kind::Stone`.
- Example: two pushers of a column on both sides of one cell that need a pulse, where glue in that cell would take one along at a wrong tick. Now: an observer each. With stone: observer + stone for up to four pistons in the lanes beside it.
- Gain: none for 2 pistons, 1 block for 3, 2 for 4. The pushers of a mmmmww column can get power from the twin or from observers of the segment 2 ticks earlier only (`lab-theory`), so pulses matter there.
- How: `Feed::glue` becomes "through what": nothing, glue, stone. `Costs` gets one kind more. Medium. `lab-tricks` lists stone as not measured. The solver first: `exact_layout.py` has terracotta (`--slick`), which passes power on as well.
- Against it: with terracotta the solver found nothing for one or two segments (`lab-tricks`), and stone does here nearly the same. So a small hope, no more.

### 1.4 No change is larger than six pistons, and none is about two groups at once

- `replace` takes 1 to 6 pistons that are close to a point (`squeeze.rs:135`). The busy segment of the core carries 7 at once and is pushed by 3 more. So it is never done anew as a whole.
- `reshare` changes the shares of one victim (`squeeze.rs:143-150`). Two segments that should both change from "one alone and two in turns" to a column of three need two changes, with a heavier flyer in between.
- Each piston goes to one place, the best at that moment, and never comes back. One that finds none ends the whole change (`squeeze.rs:125`).
- Measured: pistons of one segment in place of those that are close +0.03 +- 0.05, at most 4 pistons -0.06 +- 0.05 (`lab-when`). So "more of the same kind" does not help. What was not tried: a large change that **keeps several half-built flyers** (a beam of about 8)
  and takes out what a piston collides with, as `finish` does (`build.rs:275-292`). Medium. Only for long builds, on three segments.

### 1.5 Room of 2 blocks around the flyer (hole)

- New blocks may only be in the box of the flyer plus 2 (`board.rs:17, 49`). But the blocks of one piston may be further apart, and `Needs::far` knows how far.
- Example: victim `101000001010`, source `101010100000`, a push at tick 8. The piston has to move at 0, 2, 4, 6, so at tick 0 the glue that it pushes is 4 + 1 - 2 = **3** further (`physics.rs:547`). As the first piston of a flyer it sits in the middle, the box
  ends at 2, there is no place, and as there are no pistons yet the whole start is given up (`build.rs:279`).
- Which pistons can be the first so depends on where the clock starts, which should not matter at all.
- Costs blocks? In the end probably not, as other starts work. It wastes starts and leaves some shapes out at both ends of the flyer. How: room along x = the largest `far` of the options. Very small, but boxes get larger, so look at the time.

### 1.6 Where the look for a place stops at 6 blocks

- First only places with at most 6 new blocks (`SHORT`, `place.rs:6, 72`); further only if there is none at all.
- Example with a growth of 1.5: one block more on a segment at 14 costs 146, seven more on one at 4 cost 81. The seven are cheaper and are not looked at. That is just the case "a light front segment helps the back".
- How: the limit per segment follows from the price of the best place so far (`Price::fit` does that already for `room`, `place.rs:90`). Small, but it costs time: spreading glue is a large part of a step.

### 1.7 Restrictions that were measured or that I expect to be small

| Restriction | Line | Verdict |
| --- | --- | --- |
| Power through glue of others only if the segment that brings the piston has that glue | `column.rs:187, 225` | -0.18 +- 0.15 with any segment, but 2.9 times the time (`lab-tricks`). Worth a try only when it stagnates |
| Pistons of two arrows never take turns, only those of one arrow or dot | `plan.rs:273` | +0.02 +- 0.03 (`lab-power`) |
| Only pushers take turns | `column.rs:322` | right: sticky pistons fire all together |
| Two or more redstone blocks or glass between piston and glue only if 0 and 1 do not work | `column.rs:406` | arbitrary. A row that is there anyway can not be used by a longer spot. Not measured alone |
| New blocks to push against are redstone or glass, a new block behind a piston is glue, or redstone if it powers that piston too | `place.rs:229-243, 337` | glass elsewhere: solver found nothing |
| Every power block needs glue beside it, though one that is pushed from behind goes along as well (`layout.rs:211-221`) | `glue.rs:180` | near to "power as a part of the bar": +0.05 +- 0.20 |
| A segment has one material | `physics.rs:237` | the game allows slime and honey in one body if one part pushes the other. As many materials as you like brought nothing, so this will not either |
| A piston may not fire into the air | `physics.rs:422`, `behaviours.rs:47` | the game allows it (not tried in the simulator). Needs 4 more ticks at rest, so never with 4 moves in 12. For slow flyers it would make power much easier |
| Symmetry: the whole flyer or nothing, at most 4 images | `symmetry.rs:32, 87` | half of a flyer that is an image of itself can not be asked for |
| Words and arrows are fixed in a build; the explorer gives a new word 300 steps | `explore.rs:48` | a change of word needs several segments to follow; 300 steps for 9 segments is little. Not measured here |
| Sliding a group, and moving clusters | - | both were built and dropped (GAPS round 14, point_layout section 3). Do not do again |
| The estimate lets at most one other segment carry a piston, and only if it does not work without; it knows no power through glue of others | `schedule.rs:505-513, 397` | the builder can do both. So some graphs are called impossible or too heavy, and get another timing |

## 2. Where the search is stupid

1. **Flyers of different builders are compared with different scales (hole).** The energy has `press` in it: up to 13 blocks for a segment that was often the heaviest *in that builder* (`price.rs:39, 72-78, 190`). After a round the flyers are sorted by that
   energy (`search.rs:134-137, 181, 218`), and the worse half goes. Example with a growth of 1.5: builder A has 15 14 14 and always the same heaviest one: about 1.5^28. Builder B has 17 17 17, and each was the heaviest a third of the time: about 3 x 1.5^21. A costs
   5.7 times as much, so the PL15 flyer goes and the PL17 one stays. (`best` still remembers it, `search.rs:182`, but nobody works on it.) Also `heaviest` belongs to the builder and not to the flyer: after a swap it presses the segments of the old one.
   Fix: sort by the price without press, and let `heaviest` go along with the flyer. Very small. Dropping the worse half is worth 1.0 per segment (`lab-when`), so choosing the right half might be worth something. **Do this first.**
2. **Only the fullest tick counts.** The load is glue + power + the most pistons at any tick (`price.rs:158`); the price of a rider too (`around.rs:425`). A busy segment with 7 pistons at two of its ticks: taking one away from one of these ticks changes nothing in
   the score, so the first of two needed steps looks useless. The numbers per tick are there (`Weights`) and are thrown away. Fix: a small extra price per tick at the maximum, well below one block. Small. (I did not look
   for an old test of it.)
3. **A block stays because a piston once chose it, not because it needs it.** `needed` (`glue.rs:267`) keeps the very glue that is noted with a piston, and `remove` the very source (`place.rs:56`). If later other glue on another side could hold the piston as well, or
   another block power it, the old one still stays until the piston goes out. With two pistons on one old block both have to go out in the same change. Fix: when pruning, ask "has every piston still *some* full set, and some power?". Medium. It makes flyers clean at
   once; it is probably faster rather than lighter in the end.
4. **Heavy segments are not asked about the power that they give.** `somewhere` (`squeeze.rs:86`) looks for pistons that the heavy segment moves or holds by glue. One that it only powers is not in the list. Example: B at 15 pays a redstone block for the pull of X
   (`lab-theory`). That piston is only taken out if it happens to be close. Fix: one more condition, as `route` has it (`points.rs:652`). Then a change that is missing: take one source out, leave its pistons where they are, and power them from the lightest segment that can.
   Small. (Taking out a power block *with* its pistons brought nothing, GAPS round 1. That is another change.)
5. **The guess of what a place costs is wrong in both directions, and then only one place is tried.** Contact, glue and power are priced each on its own from the same load and added up (`around.rs:344-364`). Two blocks at the end of one path pay for the path twice.
   Three blocks on one segment pay three times the first price: 1.5 in place of 2.4 at a growth of 1.5. On top comes noise of up to 25% (`around.rs:197, 375`). Then `place.rs:147` stops as soon as the real cost is not above the guess for the next one, "it cannot get
   better". It can, as the guess is no lower bound. So of "4 tries" 1.0 to 1.2 are done (`lab-skip`). Fix: price the blocks per segment together (sum per segment, then the price). Medium. Trying more places was no gain, so better guesses are the way.
6. **Several of the best places can be the same place.** Spots that need the same, and differ only in what the others of the column do, each take one of the 3 or 4 seats (`around.rs:374-382`, said in the comment at line 112). Fix: one seat per place and needs. Small. It
   matters for the first piston of a column, mostly in starts.
7. **Many replacements put everything back.** 65 to 94% of those with one piston (`lab-when`), and they are a sixth of all. Forbidding the old place was worse. Cheaper: remember per flyer which single pistons were tried in vain. Little to gain.
8. **Two builders of a team that share out the same segment anew lose one of both** (`search.rs:336`), and they often look at the same heavy one. Give every member another heavy segment. Only from 8 segments on. Small.
9. **It does not know the goal.** All blocks count, also far below the target. A flat price below the target found flyers as light in 1.5 s as others in hours, but never lighter ones (GAPS row 14). So this is about time.

## 3. What I dislike in the code

**The same logic twice**

- Placing a piston with its glue, blocks and power: `place` + `options` (`place.rs:181-333`) and `drop_in` (`points.rs:450-578`). Only the price differs. The worst one: 1.2 and 1.3 would have to be written twice. One function with a price as argument.
- What a block does to the ones around it: `Builder::source_atoms` (`build.rs:225`) and `Layout::atoms` (`layout.rs:54`).
- When power is right or wrong: `schedule::sources` (`schedule.rs:397-431`) works it out by itself, beside `World::feeds` and `wakes`, although the head of `physics.rs` says that nothing else knows how pistons work.
- "Find this source, or check and add it": `graft` (`search.rs:358`), `repeat` (`symmetry.rs:320`), and twice in `place.rs`.
- Taking shares out and choosing new ones: `squeeze.rs:141-152` and `points.rs:320-328`.
- Drawing by turns: `squeeze.rs:104-109` and `explore.rs:426`. The number 1.6 to a power as weight: `price.rs:52, 58`, `explore.rs:79`, `estimate.rs:602`.

**Hacks and special cases**

- `rich` means two things: only shares that shove (`squeeze.rs:57`), and power through glue of others (`place.rs:11`). (`lab-tricks` says so too.)
- `explore.rs:508` sets `points = true` with the comment "it gives up soon": a flag about layouts that is misused as a limit for failures (`build.rs:278`), and it changes `first` and `heat` as well.
- `loose` is a switch of the builder, but it is a property of the flyer. `route` turns it off and on (`points.rs:641, 649`).
- `remove` returns whether two materials are enough, and `squeeze.rs:137, 150`, `build.rs:289` and `points.rs:655` ignore it. I did not find a case that goes wrong.
- `read_with` (`known.rs:187-204`) takes over glue and sources without asking whether they clash under the rules of this plan; only the materials and lost joints are checked. `lab-tricks` saw a flyer with a problem that came from there.

**Arbitrary limits** (the user wants none that matter)

- Matter for what can be found: `SHORT` 6 (`place.rs:6`), `ROOM` 2 (`board.rs:17`), 1 to 6 pistons (`squeeze.rs:135`), 6 closest (`squeeze.rs:117`), longer rows only if nothing else works (`column.rs:406`), 4 images and 16 symmetries (`symmetry.rs:32, 40`), 24 pairings
  (`mates.rs:17`), 4 other partners (`explore.rs:51`).
- Only about time or tuning: `MANY` 10 and `LEAST` 1/2 (`search.rs:10-12`), `PRESS` 13 and `LATELY` 85 (`price.rs:39-41`), 5, 10 and 50 starts (`search.rs:239-240`), 20 + 4 per piston failures (`build.rs:278`), 200 rounds of connecting (`points.rs:636`), 3 other paths (`glue.rs:5`).

**Names:** `share` is a part of the moves, a method that chooses parts, a method of the crew that sends messages, and a check in `schedule`. `close` is a method of `Area`, one of `Builder`, and a local function. `around` is a file, a struct, a function in `board.rs` and a method
of `State`. `Near` is a block and `near` a list of pistons. `places` too has three meanings.

## Order in which I would do it

2.1 (minutes, clear mistake), 2.4 and 2.2 (small), 1.1 (a) then (b), 1.2, and 1.3 after asking the solver. Before any of 1.2 and 1.3: `drop_in` and `place` into one. Test with `lab_when/one.py`, but 2.1 needs whole builds, as it is about which flyers go on.
