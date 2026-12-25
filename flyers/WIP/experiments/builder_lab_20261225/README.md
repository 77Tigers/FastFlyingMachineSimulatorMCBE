# Builder lab (2026-12-25)

Goal (user): the graph constructor (`tools/src/construct`) builds lighter flyers, faster. Eight agents work at the same time, each on one thing and on a branch of its own: five on the builder, and three that think about PL14 at 3.33 bps. The main session tests their changes alone and together,
on these graphs and on a second set that no agent has seen, and only what clearly helps gets in. Nothing is merged into master without the user.

| Branch | Job | Counts as better |
| --- | --- | --- |
| `lab-inner` | the same work done faster: where does the time go, data structures, time complexity | exactly the same flyers, less CPU time |
| `lab-skip` | work not done at all: tries that cannot succeed are dropped early by a cheap test that is never wrong | exactly the same flyers, less CPU time |
| `lab-shape` | the general shape first: the pistons as points (`build/points.rs`), with the law of reaching back and exact riders, also for small graphs | lighter in the same CPU time |
| `lab-when` | when to do what: dear tricks when it stagnates, restarts, dropping bad starts early, how the steps are given out | lighter in the same CPU time |
| `lab-tricks` | what is missing in the search space: measure with the solver which trick makes flyers lighter, add the best one | lighter, and the rest not slower |
| `lab-hubs` | hub flyers by hand: one segment that several loops share and that does many jobs (`../hubs_20261225`) | closer to PL14 |
| `lab-theory` | why glue goes sideways, and what a PL14 flyer has to look like (`../pl14_theory_20261225`) | a bound that is never wrong, and what follows from it |
| `lab-graphs` | guess which graphs end light, and write new ones with that (`../graph_guess_20261225`) | better guesses with fewer builds, closer to PL14 |

## State (03:15)

- **In `builder-lab`:** `lab-inner`, 0.85 times the CPU time on both sets of graphs, always the same flyers (measured while the computer was quiet). `gc-round2.exe` in target/release is this builder.
- `lab-tricks` is done: no local trick makes flyers lighter in the same time (terracotta, glass, power blocks in the bar, pistons back to back). Rules left out one at a time: power at a wrong time costs 1.3 to 1.6 blocks per segment at
  3.33 bps, glue against glue 0.2.
- `lab-skip` is done: one commit (`b53578c9`, cheapest places first, x0.96, same flyers) that still has to be put on top of `lab-inner`. Failing tries are cheap, that idea was wrong.
- `lab-when` is done: heat, rounds, dropping, teams, starts, the mix of the squeezers and the dear tricks all sit at their best place already. Twice the time is worth 0.8 per segment. Its sharp test is `lab_when/one.py` on its branch.
- `lab-hubs` is done for now: a hub can only pull the ones that push it, and a third one that it pushes costs 3 pistons more. The closest is PL16 with 7 to 8 above 14.
- Round two: `lab-theory`, `lab-graphs` and `lab-shape` go on; new are `lab-power` (power at the wrong time) and `lab-crew` (waiting of the builders, and `lab-skip` on top of `lab-inner`).

Read before starting: `docs/CONSTRUCTOR.md`, `../builder_speed_20261219/NOTES.md` and its `point_layout/NOTES.md`, `../graph_constructor_20261216/GAPS.md`, and sections 4 to 8 of `../five_directions_20261224/NOTES.md`.

## Rules

- `python bench.py EXE graphs STEPS SEEDS --jobs 1 --out A.json`, then with `--same A.json` for the changed one. Differences are paired by seed; look at the error, not only at the mean. 3000 to 5000 steps and 2 to 4 seeds for a first look,
  more only for what looks good. The computer has 8 cores and 15 GB for all agents: one build at a time, cargo with `-j 3`, no command over about 2 minutes.
- For "lighter" compare at the same CPU time: if a change makes a step dearer, give the old one more steps.
- Never let a single command or wait run for more than about 3 minutes: the prompt cache of a subagent lasts 5, and then everything is read again. Split it, or keep the answers so far in a file and go on from there.
- Save every 20 minutes: notes and unfinished work in a commit that starts with "WIP". A usage limit can stop anyone at any time.
- `bench.py --jobs 1` still uses up to 8 threads per build, and two runs of the same builder differ by up to 14% in time while others work. Small speed-ups are measured again by the main session when the computer is quiet.
- An idea that shows nothing in two quick looks is dropped or changed. After every few failures one idea that seems silly. "Did not work" means "not with this method".
- No flyers of the bank as starts or as a source of pieces (the user's veto). No limits that are arbitrary, no special cases for some graphs, no hack fixes, the same logic never twice. Never edit `src/` or `fastsim/`.
- The page runs the same code as wasm: no new dependencies, nothing that needs files or the clock.
- One commit per idea that helps, so that each can be tested alone. `NOTES_<branch>.md` here says what was tried, with numbers, also what did not work.
