# FastFlyer

Fast flying machines of slime and honey for Minecraft Bedrock Edition: watch them, design them, or let the computer build them.

**[Open FastFlyer in your browser](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/)** (nothing to install)

![A flyer in flight: 3.33 blocks per second at push limit 14](docs/flying.webp)

- **Watch** the flyers of the bank tick by tick, and change their blocks.
- **Design** a flyer as a graph: circles are pieces of slime or honey, blue arrows push, red arrows pull. The page builds a flyer for it while you draw.
- **Make it lighter**: it looks for changes that need a lower push limit.

![Another flyer, as blocks and as a graph](docs/picture.jpg)

## Records

The push limit is the most blocks that one piston of the flyer has to move. The game allows 12, higher ones need a changed limit. Lower is better at the same speed. These are the best flyers that we have for each:

<!-- records: written by scripts/records.py -->
| push limit | speed | blocks | |
| ---: | ---: | ---: | --- |
| **3** | 1.67 blocks/s | 6 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl3/compact_honey.flyer) |
| **6** | 2.50 blocks/s | 44 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl6/seven_segments_2p5.flyer) |
| **10** | 3.00 blocks/s | 187 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl10/nineteen_segments_3bps.flyer) |
| **14** | 3.33 blocks/s | 280 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl14/twenty_one_segments_333.flyer) |
| **19** | 3.57 blocks/s | 374 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl19/loop_of_6_and_chains_357.flyer) |
| **22** | 3.75 blocks/s | 928 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl22/four_loops_of_4_375.flyer) |
| **27** | 3.89 blocks/s | 348 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl27/loop_of_9_and_chain_389.flyer) |
| **30** | 4.00 blocks/s | 348 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl30/loop_of_5_and_chain_400.flyer) |

<details><summary>23 more, up to 4.90 blocks/s</summary>

| push limit | speed | blocks | |
| ---: | ---: | ---: | --- |
| **35** | 4.09 blocks/s | 471 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl35/loop_of_11_and_chain_409.flyer) |
| **36** | 4.17 blocks/s | 368 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl36/loop_of_6_and_chain_417_long.flyer) |
| **41** | 4.23 blocks/s | 627 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl41/loop_of_13_and_chain_423_long.flyer) |
| **44** | 4.28 blocks/s | 562 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl44/loop_of_7_and_chain_429_long.flyer) |
| **51** | 4.33 blocks/s | 975 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl51/loop_of_15_and_chain_433.flyer) |
| **53** | 4.37 blocks/s | 655 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl53/loop_of_8_and_chain_437.flyer) |
| **60** | 4.41 blocks/s | 4124 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl60/nk_square_n15.flyer) |
| **62** | 4.45 blocks/s | 2248 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl62/nk_terrace_n16.flyer) |
| **68** | 4.47 blocks/s | 5216 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl68/nk_square_n17.flyer) |
| **70** | 4.50 blocks/s | 1410 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl70/nk_terrace_n18.flyer) |
| **73** | 4.52 blocks/s | 6196 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl73/nk_lat_n19.flyer) |
| **76** | 4.55 blocks/s | 3347 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl76/nk_terrace_n20.flyer) |
| **79** | 4.56 blocks/s | 7336 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl79/nk_square_n21.flyer) |
| **83** | 4.58 blocks/s | 1003 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl83/nk_terrace_n22.flyer) |
| **86** | 4.60 blocks/s | 8660 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl86/nk_terrace_n23.flyer) |
| **88** | 4.62 blocks/s | 4608 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl88/nk_terrace_n24.flyer) |
| **93** | 4.63 blocks/s | 10112 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl93/nk_terrace_n25.flyer) |
| **94** | 4.64 blocks/s | 2650 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl94/nk_terrace_n26.flyer) |
| **99** | 4.66 blocks/s | 11448 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl99/nk_terrace_n27.flyer) |
| **100** | 4.67 blocks/s | 5984 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl100/nk_terrace_n28.flyer) |
| **106** | 4.68 blocks/s | 13108 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl106/nk_terrace_n29.flyer) |
| **107** | 4.69 blocks/s | 1723 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl107/nk_terrace_n30.flyer) |
| **520** | 4.90 blocks/s | 915 | [open it](https://77tigers.github.io/FastFlyingMachineSimulatorMCBE/?flyer=pl520/three_segments_490.flyer) |

</details>
<!-- end of records -->

They fly in our simulator, which follows the [rules of the game](docs/SIMULATION.md) tick by tick, from many starting situations ([how a flyer gets into the bank](docs/BANK.md)).

## For developers

The simulator and the builder are in Rust, the page is plain JavaScript with WebAssembly, and there is a small Python library. [How to build, test and find your way](docs/DEVELOPING.md), and [what we found out so far](flyers/RESEARCH_LOG.md).

[MIT licence](LICENSE)
