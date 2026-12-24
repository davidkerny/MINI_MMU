# Převaděč spojitosti

_Looking for the printed filament sensor? The part is in [extruder-sensor/](extruder-sensor/), how to build it in [docs/FILAMENT_SENSOR.md](../docs/FILAMENT_SENSOR.md)._

The adapter board, in English roughly *the continuity converter*. Sits between the Buddy board of the MINI (3.3 V, J23) and the MMU3 (5 V and 24 V). Three jobs: shift the signals,
let 24 V through a fuse and a protection against a wrongly wired jack, be the place where all the cables meet. No processor, no firmware, nothing to go mental.

**State: revision E, routed, files for JLCPCB ready. Nobody has built or measured it yet.** 84 x 54 mm, 2 layers.

<img src="adapter/board.png" width="800" alt="Both sides of the board">

## Order it

| | You get | 5 boards, without shipping |
|---|---|---|
| **Lazy as a pig** | JLC mounts all 22 parts: [gerbers.zip](adapter/jlc/gerbers.zip), [bom_all.csv](adapter/jlc/bom_all.csv), [cpl_all.csv](adapter/jlc/cpl_all.csv) | 27 $ |
| Only the small parts | JLC mounts 17 of them, the connectors and the fuse are yours, J5 too, its pads are big enough for an iron: `gerbers.zip`, [bom_smd.csv](adapter/jlc/bom_smd.csv), [cpl_smd.csv](adapter/jlc/cpl_smd.csv) | 14 $ + 6 $ for the rest |
| Bare boards | and a soldering evening: `gerbers.zip`, buy `bom_all.csv` at LCSC | 2 $ + 9 $ for parts, they are sold by 5 to 100 pieces |

Everything marked `OPTION` on the board stays empty, it is not in these files.

1. The 2 $ for five boards exist only in the desktop app [JLCONE](https://jlcpcb.com/help/article/jlcone-desktop-app), not on the web any more. Prices from 2026-12-24, computed from the
   [JLCPCB price list](https://jlcpcb.com/help/article/pcb-assembly-price), the quote decides.
2. Leave the settings alone: FR-4, 2 layers, 1.6 mm, HASL, 1 oz. Assembly: Economic, top side.
3. **Check the picture of the mounted parts before you pay.** The files were compared with the library of JLCPCB pad by pad, but nobody has ordered it yet.
   The one that matters most is J5: its wide gap belongs to the edge of the board, next to TP1 to TP3. **The wrong way round it sends 24 V to the signals.**
4. Only the MK4 cable needs J5, the dearest part. With the MK3 cable leave it out, it saves 7 $.
5. Something sold out? The column `MPN` says what to replace. The jack J2 has to be a type for 30 V and 2 A, most of its lookalikes are for 12 V.
6. Two mounted boards are enough? 22 $ instead of 27 $, the other three come bare.
7. **Into the EU there is more to pay.** A private person pays shipping, VAT, 3 € of duty and a 2 € fee for every kind of goods. DHL, UPS and FedEx charge another
   [364 to 416 CZK at least](https://jlcpcb.com/help/article/eu-customs-reform-faq) in the Czech Republic for paying the duty for you, more than half of what the boards cost. Compare the whole price, not only the shipping.
8. The cable to J23 is not a part of it: [how to get one](../docs/WIRING.md#the-cable-to-j23-without-crimping).

## What goes where

| Connector | What goes there |
|---|---|
| J1 | [the cable](../docs/WIRING.md#the-cable-to-j23-without-crimping) to **J23** of the Buddy board, 1:1 |
| J2 | 24 V 2 A adapter, 5.5/2.1 mm, plus in the middle |
| J6 | or 24 V by two wires from the printer, under M4 screws, [with a fuse](../docs/WIRING.md#4-24-v-from-the-printer). **J2 or J6, never both** |
| J5 | MMU with the MK4 cable |
| J3 + J4 | MMU with the MK3 cable: signals + 24 V. J4 are two holes for M4 screws, for the forks of the cable |

Pinouts, making of the cables and what to measure first: [docs/WIRING.md](../docs/WIRING.md). Pin names are on the board, the tables on its back.

## Does it need a 5 V converter?

**Not for an MMU3.** Its own power board makes 5 V from the 24 V and the cable has no wire for them.

| MMU | Takes from the adapter | Fit |
|---|---|---|
| MMU3 | 24 V and the signals | nothing. The level shifter alone needs 2 mA at 5 V, R7, D2 and D3 make them from the 24 V |
| an older one without the power board | also 5 V, about 0.1 A | U1, C1 and C2, a ready 5 V converter with three legs, 2 $. Or bring 5 V to J8 |

## Options, all empty

They cost nothing, parts are in [bom_options.csv](adapter/jlc/bom_options.csv).

| Fit | You get |
|---|---|
| U1, C1, C2 | 5 V up to 0.5 A on J3, J5 and J8 |
| J7 | all pins of J23 on a 2.54 mm header: Dupont cable instead of J1, or a breakout for another project |
| J8, Q6, R10, R11 and **D4** | a switch for 24 V up to 0.5 A on PB5: fan, light, relay. The load goes between `24V` and `OUT` |
| J8, Q6, R10, R11 and **R12** | data for a few WS2812 LEDs on PB5, with 5 V from U1. **D4 or R12, never both** |
| JP1, a drop of solder | the level shifter lives from the pin `5V` of J8. For a board that gets no 24 V |

The firmware does not drive PB5 yet. TP1 to TP3: RS485 -, RS485 +, AC fault of J5. Ideas what to hang there: [I/O bible](../docs/BUDDY_IO_BIBLE.md).

## How it works

| Block | Parts | Why like this |
|---|---|---|
| signals | Q1 to Q3 BSS138, R1 to R6 | a transistor for a wire, the cheapest shifter there is. The printer or the MMU may be off, no current creeps into the dead one |
| 24 V | F1, D1, Q4, Q5, R8, R9 | resettable fuse 1.35 A, spikes from the motors, and two transistors side by side: with plus and minus swapped in the jack they simply do not switch on. Each could carry 4 A, together they burn 0.02 W |
| 5 V for the shifter | R7, D2, D3 | a red LED and a Zener diode in one row, 3.6 mA. The LED shines = 24 V behind the fuse |

The printer pays for the 3.3 V side with 1 mA of the 50 mA J23 can give.

## Files

| File | What |
|---|---|
| [prevadec_spojitosti.pdf](adapter/prevadec_spojitosti.pdf) | the schematic to look at |
| `adapter/prevadec_spojitosti.kicad_pro` | the whole project, KiCad 7 or newer |
| `adapter/MINI_MMU.pretty` | own footprints: J1, J2, J5, F1 from the datasheets, J4 and J6 for M4 screws |
| `adapter/jlc/` | everything for the order |
| [cable-j23.pdf](cable-j23.pdf) | drawing of the cable to J23 for whoever makes it |
| `make_schematic.py`, `make_pcb.py` | generate all of it and check it: netlist against the expected one, the rules of JLCPCB. **Changed the board by hand in KiCad? Never run them again**, they would overwrite it |
