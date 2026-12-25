# For everyone who works on flyers here

**NEVER score, rank, sort or filter flyers or graphs by the mean (average) load of their segments.** Also not as a part of a formula, and not as a sum divided by the number of segments. A mean gets better by long chains far in front that do nothing but be
light, so a search that uses it makes those. The total may well go up if that makes the load even.

**What is a flyer worth, and how close is it to the next push limit?** `graph-construct worth FLYER..` (`worth` in `tools/src/construct/build/price.rs`): the push limit, with a fraction, at which only about 2 blocks would be too many. It is for any speed and has no goal in it. The PL itself does not tell
how close a flyer is: 15 in three segments is far closer to 14 than 15 in all of them.

**General solutions work better.** Nothing that is made for one push limit, one speed or one timing (14, 12 ticks, mmmmww) if it can be made for all of them: the limit and the timing come from the flyer.

Tools: [docs/TOOLS.md](docs/TOOLS.md), the builder: [docs/CONSTRUCTOR.md](docs/CONSTRUCTOR.md), what is known: [flyers/RESEARCH_LOG.md](flyers/RESEARCH_LOG.md).
