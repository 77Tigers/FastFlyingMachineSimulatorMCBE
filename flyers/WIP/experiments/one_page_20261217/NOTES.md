# One page for flyer and graph, and suggestions for graphs

Started 2026-12-17, branch `one-page`. What the user decided (GO given):

1. **One page.** Flyer left, graph right, split that can be dragged, either one full size. No separate editor page; no old links to keep.
2. **One state.** Block edits update the graph; after a graph edit the flyer is outdated until it is built. One undo, one autosave. Segments keep name and place.
3. **Numbers.** No `?`: measured on the flyer in view. After a graph edit: real load + change of the estimate, with `?`. After a build the real loads stand on the nodes.
4. **Build is a tick box.** Runs after a change of the graph only (opening a flyer never rebuilds it); first a quick flyer, then it keeps improving until there is no more gain.
   No Improve button, no effort slider. A failed build leaves the last flyer, marked outdated, with the reason.
5. **Edit / View is shared** by flyer and graph. Shortcuts follow the side the mouse is on.
6. **Menu**: per-segment and per-arrow facts that can be switched on and off (parts, length, moves, what is possible; pistons, when they fire), what limits the PL, live during playback.
   "length" stays the word.
7. **Suggestions**: small changes of the graph that lower the PL. ONLY the PL counts, never slower, segments may be added (say so). Not too sweeping; segments need not keep their moves meanwhile.
   Several smart suggesters, each with its own idea, as with squeezers; what does not beat random changes in a fair test is deleted. Hover shows the change (white glow), click applies it.
8. Multiplayer: only the host edits the graph.

Order: page, numbers, menu, suggestions. The user's friend has points too; they come later. Merge into master only with the user.

## Facts measured before the start

- Bank flyers up to PL20 (80): the editor's PL was right for 19, too low for 49, too high for 12. Per segment (11 flyers) more than half were too high.
- `graph-construct timing` reads 75 of these 80, so a build can start from them.
- All changes of one move (another segment does it, or a push becomes a pull) on 11 bank flyers: the estimate sees almost nothing lighter in good graphs, but many ties. 0.1-0.15 s per change with 8-12 segments.
- The logs of the night searches hold 7467 graphs with a built flyer. Of 6008 complete ones 47% have a lighter known graph one changed move away, 78% two, 89% three: a test set for suggesters.
- Often several segments are equally heavy (48% of those graphs; 6 of 12 in the PL15 flyer), so one change alone often cannot lower the PL.

## Step 1: one page (commit 20f8856)

Built flyers measure as the graph they were made for: 60 of 60 once `cycle.js` multiplies the cycle by the rounds in which events repeat exactly.

## Step 2: numbers after a change of the graph

`numbers_test.mjs` turns one push of a bank flyer (up to PL20) into a pull or back, builds the new graph from that flyer with
`graph-construct build --from` (one seed), and `numbers_score.mjs` compares the guesses with the built loads, segment by segment.
158 builds that fly (2026-12-17):

| guess | segment error | PL error | PL bias |
|---|---|---|---|
| estimate alone | 2.25 | 1.42 | -1.37 |
| real + change of the estimate | 2.70 | 3.35 | +1.70 |
| the same, only at the two ends of the arrow (others stay as measured) | 3.05 | 3.51 | +1.28 |
| real, unchanged | 3.23 | 4.35 | -0.56 |
| **lower of real + change and estimate + 1** (used) | 2.29 | 1.51 | -0.77 |

- 65 of the changes are on flyers heavier than the estimate of their graph (two-segment flyers at PL12-16 that build at 8, the PL15 four
  segment ring at 9): there a build from the flyer gets far lighter and only the estimate is right (PL error 0.92). On the other 93,
  real + change has less bias (-0.59 against -1.69), the same PL error.
- Segments away from the change really change when built: keeping their measured load guesses worse (3.00 against 2.56). After one flip
  the estimate of such a segment moves by ±1-2 in half the cases too, and that is not from other words: preferring the old words changes it
  as little as nothing (noise test, 302 flips). The power blocks, tentacles and lengths are shared out over all segments again.
- The app's builds run 8 seeds in several rounds, so they are lighter than these one-seed builds: the bias of the estimate alone is smaller there.

The timing search can prefer given words (`prefer` in `schedule`/`estimate`): the panel gives it the words of the flyer in view. After a flip,
untouched segments keep their word in 79 of 191 cases instead of 13, at the same PL (55 flips), so a build from the flyer can keep their blocks.
`prefer_test.mjs` builds each flip from the flyer twice, with the timing of the free search and with the preferring one: 153 pairs that fly,
62 with other words. Preferring is lighter in 36, heavier in 5, -1.87 PL on average (lighter in all loads in 45). It stays.

## Step 3: the menu (commit 16eb834) and the user's points (2026-12-17 night)

The user: the pistons of an arrow are almost always its number of moves (dropped); moves per cycle are always shown (no switch);
"Live while it plays" is very good; diagnostics should say more with less and look better (ideas to discuss). Also: the middle of the
graph stays in the middle when the divider moves; an arrow alone between two segments is straight; layout is a list with a third,
isometric choice; Build is a setting in the Graph tab and its state is in the bar above the graph, in Edit mode only.

## Step 4: suggestions

`viewer/graph/suggest.js`: six suggesters, each from what makes the heaviest segments heavy (carry: a light segment brings one of their
pistons; pull: a push into a segment that is pushed often becomes a pull; shorten: an arrow that makes it long changes; partners: fewer
partners, no tentacles; power: a second pusher shares redstone; helper: a new segment takes over half of what it brings). A beam search
(3 graphs kept, 3 rounds, 80 estimates at 20000 steps) puts changes together and yields every graph with a lower estimated PL.

`tools/graph_suggest.mjs --test` (same search, same number of estimates; random = all changes of one move in random order):

- 68 bank flyers up to PL20, the best suggestion built from the flyer: estimate lower for 38 (suggesters) and 39 (random); built lighter
  than both the flyer and the unchanged graph built again for only 3 each. Bank flyers are records: hard to beat by one change.
- 40 logged graphs (search results), the 4 best suggestions built: built lighter for 26 of 40 with both, by 46 and 47 PL in all.
- So far the suggesters are no better than random changes ranked by the estimate: what helps is the estimate's ranking and building
  the best. `change_study.mjs` builds every change that a suggester proposes and a random sample of others, to find out which changes
  really build lighter.
- On the page: after flipping one arrow of the PL16 five-segment flyer (built at PL23), three suggestions built at PL20 within a minute,
  and taking one put that flyer in view.
