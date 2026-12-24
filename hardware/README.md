# Převaděč spojitosti

_Looking for the printed filament sensor? The part is in [extruder-sensor/](extruder-sensor/), how to build it in [docs/FILAMENT_SENSOR.md](../docs/FILAMENT_SENSOR.md)._

The adapter board, in English roughly *the continuity converter*. Sits between the Buddy board of the MINI (3.3 V, J23) and the MMU3 (5 V and 24 V). Three jobs: shift the signals,
let 24 V through a fuse and a protection against a wrongly wired jack, be the place where all the cables meet. No processor, no firmware, nothing to go mental.

**State: revision B, routed, files for JLCPCB ready. Nobody has built or measured it yet.** 72 x 54 mm, 2 layers.

<img src="adapter/board.png" width="800" alt="Both sides of the board">

## Order it

| | You get | 5 boards, without shipping |
|---|---|---|
| **Cheapest** | bare boards and a soldering evening. Upload [gerbers.zip](adapter/jlc/gerbers.zip), buy [bom_all.csv](adapter/jlc/bom_all.csv) at LCSC | 2 $ + 11 $ for parts, they are sold by 5 to 100 pieces |
| **Reasonable** | JLC mounts the 17 small parts: + [bom_smd.csv](adapter/jlc/bom_smd.csv), [cpl_smd.csv](adapter/jlc/cpl_smd.csv). Connectors and the fuse are yours, J5 too, its pads are big enough for an iron | 14 $ + 7 $ for the rest |
| **Lazy as a pig** | JLC mounts everything: + `bom_all.csv`, [cpl_all.csv](adapter/jlc/cpl_all.csv) | 28 $ |

1. The 2 $ for five boards exist only in the desktop app [JLCONE](https://jlcpcb.com/help/article/jlcone-desktop-app), not on the web any more. Prices from 2026-12-24, computed from the
   [JLCPCB price list](https://jlcpcb.com/help/article/pcb-assembly-price), the quote decides.
2. Leave the settings alone: FR-4, 2 layers, 1.6 mm, HASL, 1 oz. Assembly: Economic, top side.
3. **Check the picture of the mounted parts before you pay.** The files were compared with the library of JLCPCB pad by pad, but nobody has ordered it yet.
   The one that matters most is J5: its wide gap belongs to the edge of the board, where the text `WIDE GAP` is. **The wrong way round it sends 24 V to the signals.**
4. Only the MK4 cable needs J5, the dearest part. With the MK3 cable leave it out, the lazy build then costs 21 $.
5. Something sold out? The column `MPN` says what to replace. The jack J2 has to be a type for 30 V and 2 A, most of its lookalikes are for 12 V.

## What goes where

| Connector | What goes there |
|---|---|
| J1 | cable to **J23** of the Buddy board, 1:1, JST XH 2.5 mm |
| J7 | three wires 1:1 from **J9** (`FILAMENT SENSOR`) of the Buddy board. **The board has no 5 V without it** |
| J8 | the filament sensor that used to sit in J9 |
| J2 | 24 V 2 A adapter, 5.5/2.1 mm, plus in the middle |
| J5 | MMU with the MK4 cable |
| J3 + J4 | MMU with the MK3 cable: signals + 24 V |

Pinouts, making of the cables and what to measure first: [docs/WIRING.md](../docs/WIRING.md). Pin names are on the board, the tables on its back.

## Solder bridges

| Bridge | As it comes | The other way |
|---|---|---|
| JP1 | 1-2: 5 V from the Buddy board | 2-3: 5 V from U1. Cut 1-2 first |
| JP2 | 1-2: the MMU side works with 5 V | 2-3: 3.3 V, for other projects. Cut 1-2 first. **The MMU needs 5 V** |
| JP3 | open | closed: GND of the sensor cable joined with GND of the board, a second ground path to the printer |

## Empty places for later

They cost nothing, parts are in [bom_options.csv](adapter/jlc/bom_options.csv).

| Fit | You get |
|---|---|
| U1, C1, C2, JP1 to 2-3 | own 5 V, 0.5 A, independent of the printer |
| J10 | 24 V by two wires from the printer instead of the jack, [with a fuse](../docs/WIRING.md#4-24-v-from-the-printer). **One 24 V source only, J2 or J10** |
| J11 | all pins of J23 on a 2.54 mm header: Dupont cable instead of J1, or a breakout for another project |
| J6, Q5, R12, R13 | 5 V input or output on PB5, or data for a few WS2812 LEDs |
| J12, Q6, R14, R15, D4 | a switch for 24 V up to 0.5 A on PB5: fan, light, relay. The load goes between `+24V` and `OUT` |

PB5 can do one of the last two, not both. The firmware drives neither of them yet. TP1 to TP4: RS485 -, RS485 +, AC fault of J5, 24 V behind the fuse.
Ideas what to hang there: [I/O bible](../docs/BUDDY_IO_BIBLE.md).

## How it works

| Block | Parts | Why like this |
|---|---|---|
| signals | Q1 to Q3 BSS138, R1 to R6 | a transistor for a wire, the cheapest shifter there is. The printer or the MMU may be off, no current creeps into the dead one |
| 24 V | F1, D1, Q4, R10, R11 | resettable fuse 1.35 A, spikes from the motors, and Q4: with plus and minus swapped in the jack it simply does not switch on |
| 5 V | J7, JP1 | the Buddy board already has a converter, why pay for another one. The adapter takes less than 10 mA, an MMU without its own power board about 100 mA more |
| LEDs | D2 red, D3 green | 24 V behind the fuse, 5 V |

The printer pays for the 3.3 V side with 1 mA of the 50 mA J23 can give.

## Files

| File | What |
|---|---|
| [prevadec_spojitosti.pdf](adapter/prevadec_spojitosti.pdf) | the schematic to look at |
| `adapter/prevadec_spojitosti.kicad_pro` | the whole project, KiCad 7 or newer |
| `adapter/MINI_MMU.pretty` | footprints drawn from the datasheets: J1, J2, J4, J5, F1 |
| `adapter/jlc/` | everything for the order |
| `make_schematic.py`, `make_pcb.py` | generate all of it and check it: netlist against the expected one, the rules of JLCPCB. **Changed the board by hand in KiCad? Never run them again**, they would overwrite it |
