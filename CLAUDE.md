# For everyone who works on flyers here

**NEVER score, rank, sort or filter flyers or graphs by the mean (average) load of their segments.** Also not as a part of a formula, and not as a sum divided by the number of segments. A mean gets better by long chains far in front that do nothing but be
light, so a search that uses it makes those. The total may well go up if that makes the load even.

**How close is a flyer to the next push limit?** `graph-construct close FLYER..`: the PL, and how many blocks are too many for the next two push limits. For any speed. The PL itself does not tell how close a flyer is: 15 in three segments is far closer to 14 than 15 in all of them. A score must not be against big flyers either:
segments at or below the next limit do not count (the older `worth` counted them, do not use it).

**One score decides in searches**: the PL per second that a step is expected to gain below the best flyer so far, [tools/next_step.py](tools/next_step.py). `python tools/breed.py` is the search that uses it, for any speed. **Size is never a penalty**: large flyers are probably where the lightest ones are. Do not make up another number to choose graphs, steps or build lengths by; if the score is wrong
somewhere, repair the score. Other numbers (`close`, loads, partners) are for people to look at. `python tools/next_step.py LOG..` tests it on real builds.

**A finding is only done when it is applied.** Whoever finds something that makes flyers, predictions or searches better puts it into the shared tools (`tools/`, the page) wherever it can help, and tests it there. If it stays out, the notes say why. Findings that still have to be applied are in [docs/TO_APPLY.md](docs/TO_APPLY.md); look there before you start something new.

**Never draw a flyer or a graph yourself**: no matplotlib cubes, no SVG, no HTML of your own. `python tools/picture.py OUT.png FILE..` takes the picture from our own page, so it has the blocks of the game: flyers, graphs (`.t`, page text, a line of a log), or both side by side (`--show both`).
If it cannot show what you need, extend it or the page. Look at every picture before you show it. Charts of numbers (axes, bars) are fine with matplotlib.

**Run the tests on your own computer before a push.** GitHub only runs them when something comes into master (or by hand), and that run has to pass: every `git push` says how the last one ended, so repair it if it failed. Never wait for a run. A test that needs a new package needs it in `.github/workflows/tests.yml` too.

**Long jobs run in a box**: `python tools/boxed.py COMMAND..` (builds, searches, comparisons, everything over a minute). On 1 January 2027 searches side by side took all memory, and other programs on the laptop crashed.

**General solutions work better.** Nothing that is made for one push limit, one speed or one timing (14, 12 ticks, mmmmww) if it can be made for all of them: the limit and the timing come from the flyer.

**Never leave data where it gets deleted** if it could be useful later: not in a temporary folder, not only in the folder of an agent. An `out/` folder of the experiment is fine, git ignores it but it stays on the computer. Git itself must stay small: only small packed logs that others
learn from go into [flyers/data/](flyers/data/), and good flyers into the folder of the experiment (`git add -f`), novel ones into the bank.

**All builds are in one database**: `python flyers/data/builds.py add LOG..` after a run (which graph, how, what came out; any speed), `Builds().rows()` to learn from it. A log has one JSON line per build with the graph itself, not only its name.

Tools: [docs/TOOLS.md](docs/TOOLS.md), the builder: [docs/CONSTRUCTOR.md](docs/CONSTRUCTOR.md), what is known: [flyers/RESEARCH_LOG.md](flyers/RESEARCH_LOG.md).
