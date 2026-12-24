# Převaděč spojitosti

_Looking for the printed filament sensor? The part is in [extruder-sensor/](extruder-sensor/), how to build it in [docs/FILAMENT_SENSOR.md](../docs/FILAMENT_SENSOR.md)._

The adapter board, in English roughly *the continuity converter*. Sits between the Buddy board of the MINI (3.3 V, J23) and the MMU3 (5 V and 24 V). Three jobs: shift the signals,
let 24 V through a fuse and a protection against a wrongly wired jack, be the place where all the cables meet. No processor, no firmware, nothing to go mental.

**State: revision D, routed, files for JLCPCB ready. Nobody has built or measured it yet.** 84 x 54 mm, 2 layers.

<img src="adapter/board.png" width="800" alt="Both sides of the board">

## Order it

| | You get | 5 boards, without shipping |
|---|---|---|
| **Lazy as a pig. Take this one** | JLC mounts everything, the board makes its own 5 V and **J23 is the only cable to the printer**: [gerbers.zip](adapter/jlc/gerbers.zip), [bom_all_own_5v.csv](adapter/jlc/bom_all_own_5v.csv), [cpl_all_own_5v.csv](adapter/jlc/cpl_all_own_5v.csv) | 30 $ |
| The same without the converter | the 5 V need a second cable, from J9 of the printer: `gerbers.zip`, [bom_all.csv](adapter/jlc/bom_all.csv), [cpl_all.csv](adapter/jlc/cpl_all.csv) | 27 $ |
| Only the small parts | JLC mounts 19 of them, the connectors and the fuse are yours, J5 too, its pads are big enough for an iron: `gerbers.zip`, [bom_smd.csv](adapter/jlc/bom_smd.csv), [cpl_smd.csv](adapter/jlc/cpl_smd.csv) | 14 $ + 6 $ for the rest |
| Bare boards | and a soldering evening: `gerbers.zip`, buy `bom_all.csv` at LCSC | 2 $ + 11 $ for parts, they are sold by 5 to 100 pieces |

1. The 2 $ for five boards exist only in the desktop app [JLCONE](https://jlcpcb.com/help/article/jlcone-desktop-app), not on the web any more. Prices from 2026-12-24, computed from the
   [JLCPCB price list](https://jlcpcb.com/help/article/pcb-assembly-price), the quote decides.
2. Leave the settings alone: FR-4, 2 layers, 1.6 mm, HASL, 1 oz. Assembly: Economic, top side.
3. **Check the picture of the mounted parts before you pay.** The files were compared with the library of JLCPCB pad by pad, but nobody has ordered it yet.
   The one that matters most is J5: its wide gap belongs to the edge of the board, where the text `WIDE GAP` is. **The wrong way round it sends 24 V to the signals.**
4. Only the MK4 cable needs J5, the dearest part. With the MK3 cable leave it out, it saves 7 $.
5. Something sold out? The column `MPN` says what to replace. The jack J2 has to be a type for 30 V and 2 A, most of its lookalikes are for 12 V.
6. Two mounted boards are enough? 23 $ instead of 30 $, the other three come bare.
7. **Into the EU there is more to pay.** A private person pays shipping, VAT, 3 € of duty and a 2 € fee for every kind of goods. DHL, UPS and FedEx charge another
   [364 to 416 CZK at least](https://jlcpcb.com/help/article/eu-customs-reform-faq) in the Czech Republic for paying the duty for you, more than half of what the boards cost. Compare the whole price, not only the shipping.
8. The cable to J23 is not a part of it: [how to get one](../docs/WIRING.md#the-cable-to-j23-without-crimping).

## What goes where

| Connector | What goes there |
|---|---|
| J1 | [the cable](../docs/WIRING.md#the-cable-to-j23-without-crimping) to **J23** of the Buddy board, 1:1 |
| J7, J8 | only for a board without its own 5 V: three wires 1:1 from **J9** (`FILAMENT SENSOR`) of the Buddy board to J7, the sensor that used to sit there to J8 |
| J2 | 24 V 2 A adapter, 5.5/2.1 mm, plus in the middle |
| J5 | MMU with the MK4 cable |
| J3 + J4 | MMU with the MK3 cable: signals + 24 V. J4 are two holes for M4 screws, for the forks of the cable |

Pinouts, making of the cables and what to measure first: [docs/WIRING.md](../docs/WIRING.md). Pin names are on the board, the tables on its back.

## Settings

| | As it comes | The other way |
|---|---|---|
| R17 or R18, 0 Ω | R18: 5 V from the own converter. R17: 5 V from the Buddy board. JLC mounts the right one | move the resistor. **Never both** |
| JP2 | closed: the MMU side works with 5 V | cut, and 100 Ω in R16: 3.3 V, for other projects. **The MMU needs 5 V** |
| JP3 | open | closed: GND of the sensor cable joined with GND of the board, a second ground path to the printer |

R16 is a resistor on purpose: forget to cut JP2 and the printer gets 17 mA, not 5 V straight into its processor.

## Empty places for later

They cost nothing, parts are in [bom_options.csv](adapter/jlc/bom_options.csv).

| Fit | You get |
|---|---|
| U1, L1, D5, C1 to C3, and R18 instead of R17 | own 5 V, up to 0.7 A, when the board came without it |
| two M4 screws into J10 | 24 V by two wires from the printer instead of the jack, [with a fuse](../docs/WIRING.md#4-24-v-from-the-printer). **One 24 V source only, J2 or J10** |
| J11 | all pins of J23 on a 2.54 mm header: Dupont cable instead of J1, or a breakout for another project |
| J6, Q5, R12, R13 | 5 V input or output on PB5, or data for a few WS2812 LEDs |
| J12, Q6, R14, R15, D4 | a switch for 24 V up to 0.5 A on PB5: fan, light, relay. The load goes between `+24V` and `OUT` |

PB5 can do one of the last two, not both. The firmware drives neither of them yet. TP1 to TP4: RS485 -, RS485 +, AC fault of J5, 24 V behind the fuse.
Ideas what to hang there: [I/O bible](../docs/BUDDY_IO_BIBLE.md).

## Where the 5 V come from

| | Price per board | Heat | Verdict |
|---|---|---|---|
| **U1**, a switching converter from six parts | 0.63 $ mounted | 0.2 W | **take this one.** One cable less, up to 0.7 A |
| the Buddy board, cable from J9 | 0 $ | none | a second cable and the sensor moves. 300 mA for everything, enough for any MMU |
| a ready switching module, 0.5 A | 1.42 $ | 0.1 W | the same thing for twice the money |
| a linear 78M05 | 0.29 $ | 0.2 W, **2 W with an MMU without its power board** | an oven. Not on this board |

Prices of JLCPCB from 2026-12-24 with soldering, heat computed for 24 V and 10 mA, or 110 mA with the old MMU.

## How it works

| Block | Parts | Why like this |
|---|---|---|
| signals | Q1 to Q3 BSS138, R1 to R6 | a transistor for a wire, the cheapest shifter there is. The printer or the MMU may be off, no current creeps into the dead one |
| 24 V | F1, D1, Q4, Q7, R10, R11 | resettable fuse 1.35 A, spikes from the motors, and two transistors side by side: with plus and minus swapped in the jack they simply do not switch on. Each could carry 4 A, together they burn 0.02 W |
| 5 V | U1 and R18, or J7 and R17 | own converter, or the one of the Buddy board at the end of a cable |
| LEDs | D2 red, D3 green | 24 V behind the fuse, 5 V |

The printer pays for the 3.3 V side with 1 mA of the 50 mA J23 can give.

## Files

| File | What |
|---|---|
| [prevadec_spojitosti.pdf](adapter/prevadec_spojitosti.pdf) | the schematic to look at |
| `adapter/prevadec_spojitosti.kicad_pro` | the whole project, KiCad 7 or newer |
| `adapter/MINI_MMU.pretty` | own footprints: J1, J2, J5, F1 from the datasheets, J4 and J10 for M4 screws |
| `adapter/jlc/` | everything for the order |
| [cable-j23.pdf](cable-j23.pdf) | drawing of the cable to J23 for whoever makes it |
| `make_schematic.py`, `make_pcb.py` | generate all of it and check it: netlist against the expected one, the rules of JLCPCB. **Changed the board by hand in KiCad? Never run them again**, they would overwrite it |
