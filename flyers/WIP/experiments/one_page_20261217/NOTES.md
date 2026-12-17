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
