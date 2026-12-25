# What to do next with a flyer or a graph: one score (2026-12-25, evening)

Agreed with the user (discussion from 20:10 on). The question: there are graphs and flyers, more or less finished, and some computer time. What next?

**The score of an option** is the push limit z at which one could not decide between a finished flyer with z and going on with it: what one expects to gain below z is just what the work costs, `E[max(0, z - PL afterwards)] = cost`. ('Pandora's problem', Weitzman 1979: always taking the option with the lowest z
is the best that one can do if the chances are right and the options have nothing to do with each other.) One number for flyers, graphs and lego, for any speed, with no goal in it. Results count as whole push limits. The only setting is the price of time, in PL per hour.

**The chances:** every block that is too heavy goes away with its own chance, `1 - exp(-rate x work)`. So a PL of g is reached with the product over all blocks above g. The rate is not known: it is learned from what has happened, first to this flyer, then to others of its graph, then to all graphs. Work without
success lowers it for the flyer and a little for its relatives. (Checked before: `../joined_engines_20261225/chances.py`.)

**Lego:** a gap and a plug have a score only together. A connection costs: a new partner, a fixed price if it has to reach back at all, a little per block. A plug far back is worth much, as it can serve everything ahead of it; one far ahead hardly anything. A plug is worth what the best score gains by having it.

**Success** is a lower PL in the same time against the old ways, over many races at several speeds, on graphs that nothing was chosen with. `record.py` writes down what building and polishing do to many flyers; `race.py` replays races from that.

Out of bounds: pieces cut from bank flyers (the user's veto). The bank graphs in `record.py` are only a track to race on.
"""

**Later, from the user (20:50):** pieces of any size with the same rules, also a chain at the end or one segment. Power as a third kind of connection beside pushes and pulls (a piston needs power at a tick, a segment can give it): it hardly reaches, so pieces have to know their blocks for that. Steps
with pieces only change what is around the connection: a way to very large graphs.
