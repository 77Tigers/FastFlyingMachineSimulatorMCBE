# The paper

A guide to how fast flyers work and how ours are made, written by its author and Claude together. It grows like a tree: a **plan** (at most 60 words: what the reader should understand, why it stands here, what shows it, and never just a list of its parts) is replaced by more plans or by a **leaf**, the finished text (one idea, one figure, about 200 words).

```sh
npm ci --prefix viewer
cargo build --release --target wasm32-unknown-unknown --lib
python paper/paper.py
```

That opens the page: one document to write in, comments beside it (select words, then Comment), and an outline whose lines can be dragged. It saves by itself. Grey text under a heading with "plan" is a plan, white text is finished. The published site does not have the paper yet.

## Rounds

The author writes, comments and answers in any order, and clicks **Send to Claude** (or says so in the chat) whenever they like: nothing has to be complete. Claude then:

1. reads `python paper/paper.py inbox`: everything since the last round;
2. writes the next plans and leaves as a batch and puts it in with `grow FILE` (format: `read_batch` in [paper.py](paper.py)), answers with `reply`, closes with `close`, takes out with `cut`;
3. runs `check`, and ends with `finish "what is new"`.

Silence is not a no: plans without a comment may grow. A question without an answer stays open, and Claude first works on what does not depend on it. A comment that says to cut something is enough to do that.

## Rules for Claude

- **Disagree.** Say so on the page (`!!`), also about the author's own words. No objection just to have one.
- What the author wrote is never replaced: `grow` makes a suggestion of it, with `why:`. Learn from the author's edits how the next texts should sound.
- Ask (`??`) with a guess, so that yes is enough. Mark what the notes do not settle (`~~`); never fill a gap with something that sounds right.
- A term is explained once, in the node that has it under `introduces:`, and not used before that.
- Chapters keep the readers apart, not boxes. The most important thing comes first.
- When all of a chapter is written, read it in one go as a newcomer and ask what is still unclear.

## Figures

A line of its own: `::flyer flyers/bank/pl3/compact_slime.flyer | caption`, `::strip front mmmww, back wwmmm | caption`, or `::plan kind: what it will show`. New kinds go into [figures.js](../viewer/paper/figures.js), and their name into `FIGURES` in paper.py. The editor (document.js, paper.js) is made with ProseMirror: use what it has before writing something new.
