title: A segment as a word
kind: leaf
introduces: slot, word

Moving one block takes two ticks. So we cut time into **slots** of two ticks, and in each slot a segment either moves (`m`) or waits (`w`). What it does over and over is its **word**.

::strip front mmmww, middle wmmmw, back wwmmm | Three segments that all fly at 3 bps, each a slot later than the one above it.

There are 5 slots to a second, so the word gives away the speed: `mmmww` moves 3 blocks in 5 slots and makes 3 bps. `mmww` makes 2.5, and `mmmmww` makes 3.33.

A segment that always moved would be faster still. But a piston has to push it, and a piston has to stand still while it does. The waits are where the pushing gets done.
