# Why is a graph not enough? The plan for 2026-12-29, until 14:00
Read this again after every compaction. Agreed with the user at 04:30; it begins when the user says so.

**The question (the user's words):** "each graph should be ENOUGH to reconstruct the flyer", "investigate further what stops graphs hitting their peak PL. why is a graph not enough? be ambitious." "treat it as a research project, with a report to hand in. it should not be a formal paper, but should have the same standards when it comes to being correct. focus on telling a story and suggesting possible explanations. don't massage the data though. present whatever data you find, no matter what." "we are having fun". "I especially like 'give hints'. you could experiment with different types of hints." "brute force searching does not work anymore."

Blocks of bank flyers may be used here (the old veto is off).

1. **What is missing? (main part)** Break and repair (take 1, 2, 4, 8.. segments out of a good flyer: how many can the builder fill in again?). Hints (the graph plus one piece of what the good flyer knows: rough places, places with an error, who makes which move with which piston, the outline, one segment as it is ..). Badly searched or badly judged (does the formula of the first layout like the layout of the good flyer?). Blocked (how often would a change be lighter if nobody was in the way, and how many would have to move?).
2. **Repair what 1 finds.** Rough places: the first layout. Who makes which move: change pistons more. Space: radiation (random segments seem heavier for a while), bubble (the same, aimed at the neighbours of a problem), making room recursively. Nothing clear: speed.
3. **Sure things in between.** The series that begins at half the usual steps, with new seeds, then into the builder and the page. 8 threads on one flyer with 80 to 150 segments (the user expects 4 + 4 to be much worse there). Speed.
4. **Records without brute force**, only if 2 gave something: the best graphs at 3.33 and 3 bps with hard backs, judged again by the better builder.
5. After that whatever looks best.

**Rules.** Some graphs are kept apart and never tuned on (`HELD_OUT` in the notes); only what wins there too goes into the builder. Enough seeds, new seeds to confirm, how many ideas were tried is part of the report. What fails is written down. Runs of at most 50 minutes. Not into master without the user. Simulators stay as they are.

**To hand in:** `REPORT.md` with pictures (`tools/picture.py`) and charts, a story in plain English, all data that was found, what is not known, `NOTES.md` for the details.
