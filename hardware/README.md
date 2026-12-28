# Převaděč spojitosti

_Looking for the printed filament sensor? The part is in [extruder-sensor/](extruder-sensor/), how to build it in [docs/FILAMENT_SENSOR.md](../docs/FILAMENT_SENSOR.md)._

The adapter board, in English roughly *the continuity converter*. Sits between the Buddy board of the MINI (3.3 V, J23) and the MMU3 (5 V and 24 V). Four jobs: shift the signals,
let 24 V through a fuse, a protection against a wrongly wired jack and a switch, make 5.6 V, be the place where all the cables meet. No processor, no firmware, nothing to go mental.

Pepa Cajzl, our imaginary friend from Prague, asked where to download the driver for it. He got a škopek and a soldering iron.

**State: revision G14, Dragon Edition, files for JLCPCB ready. The signals were simulated, nobody has built or measured the board yet.** 84 x 54 mm, 2 layers.
**Build it and use it [at your own risk only](../README.md#mini_mmu)**, without any warranty.

<img src="adapter/board.png" width="800" alt="Both sides of the board">

## Order it

| | You get |
|---|---|
| **Lazy as a pig** | JLC mounts everything but J23, [the cable](../docs/WIRING.md#the-cable-to-j23-without-crimping) gets soldered instead of it: [gerbers.zip](adapter/jlc/gerbers.zip), [bom_all.csv](adapter/jlc/bom_all.csv), [cpl_all.csv](adapter/jlc/cpl_all.csv) |
| Only the small parts | JLC mounts 58 of them, the connectors, the fuse, the coil and two capacitors are yours, J5 too, its pads are big enough for an iron: `gerbers.zip`, [bom_smd.csv](adapter/jlc/bom_smd.csv), [cpl_smd.csv](adapter/jlc/cpl_smd.csv) |
| Bare boards | and a soldering evening: `gerbers.zip`, buy `bom_all.csv` at LCSC, they sell the parts by 5 to 100 pieces |

J8, marked `OPTIONAL`, and its parts D8, D9, Q6 and R15 to R17 stay empty, and so do J23 and the row of ten holes under it. They are not in these files.

1. Leave the settings alone: FR-4, 2 layers, 1.6 mm, HASL, 1 oz. Assembly: Economic, top side.
2. **Check the picture of the mounted parts before you pay.** The files were compared with the library of JLCPCB pad by pad, but nobody has ordered it yet.
   The one that matters most is J5: its wide gap belongs to the edge of the board, next to the three test holes. **The wrong way round it sends 24 V to the signals.**
3. Only the MK4 cable needs J5. With the MK3 cable leave it out.
4. Something sold out? The column `MPN` says what to replace. The jack J2 has to be a type for 30 V and 2 A, most of its lookalikes are for 12 V.
5. JLCPCB can mount only two boards out of five, the other three come bare.
6. J23 is not in the files on purpose: the wires of the cable go straight into the row of holes under it, and JLCPCB does not have it in stock (2026-12-25). Want the connector? Solder in a Molex 55932-1010.
7. Into the EU there are VAT, duty and the fee of the courier on top, [the rules](https://jlcpcb.com/help/article/eu-customs-reform-faq).
8. The cable to J23 is not a part of it: [how to get one, even in the same parcel](../docs/WIRING.md#the-cable-to-j23-without-crimping).

## What goes where

| Connector | What goes there |
|---|---|
| J23 | [the cable](../docs/WIRING.md#the-cable-to-j23-without-crimping) to J23 of the Buddy board. The same connector as there, the cable has no wrong end. Or no connector and the wires soldered into J7 |
| J2 | 24 V 2 A adapter, 5.5/2.1 mm, plus in the middle |
| J6 | or 24 V by two wires from the printer, under M4 screws, [with a fuse](../docs/WIRING.md#4-24-v-from-the-printer). **J2 or J6, never both** |
| J5 | `MMU MK4 CABLE` |
| J3 + J4 | `MMU MK3S CABLE`: signals + 24 V. [Brown wire to `BROWN`](../docs/WIRING.md#2-mmu3), the printed colours only show which way round the plug goes, white and blue may be one pin off. J4 are two holes for M4 screws, for the forks of the cable |

Pinouts, making of the cables and what to measure first: [docs/WIRING.md](../docs/WIRING.md). What breaks when: [docs/FAILURE_MODES.md](../docs/FAILURE_MODES.md). Pin names are on the board, the tables on its back.

## Who switches the MMU on

Three pairs of pads, `MMU POWER`, at the left edge, between the lights of the MINI and those of the MMU. A drop of solder joins a pair, nothing ever gets cut.

| Pads | From the factory | The MMU has 24 V when |
|---|---|---|
| **`WITH MINI`** | **joined** | the printer is on (3.3 V from J23) |
| `ALWAYS ON` | open | the 24 V is there, the printer does not matter. For tests on the table. Wins over the other two |
| `FW TRIG` | open | together with `WITH MINI`: the printer is on and PB5 is not low. **Prepared only, the firmware does not drive PB5** |

| Like | Do this |
|---|---|
| MK3, the MMU lives and dies with the printer | nothing, it comes that way. Or 24 V from the printer to J6 and join `ALWAYS ON` |
| MK4, the firmware switches the MMU | join `FW TRIG` as well, and write the firmware first |

## Lights

In the corners, next to what they speak about.

| Light | Shines when |
|---|---|
| `MINI DATA`, white | the cable to J23 is right. **Blinks when the printer talks** |
| `MINI 3V3`, yellow | the printer is on and the cable to J23 is right |
| `MMU 5V6`, green | the converter works. A faint glow without 24 V is only a leak from the printer, harmless |
| `MMU DATA`, white | the MMU is connected and has power. **Blinks when the MMU talks**, dark without its cable |
| `24V IN` | 24 V came to J2 or J6 |
| `24V OUT`, `MMU ON` | they got through the fuse, the protection and the switch, the MMU has them. **Dark with the printer off**, that is right |
| `WRONG` with a lightning, **red** | plus and minus of the input are swapped, unplug it |

A message lasts half a millisecond, no eye sees that, so the board makes the light go out for 13 to 53 ms. No firmware in it. Simulated, not seen yet.

Do not want the two `DATA` lights? Leave out C9, C10, D10 to D13, Q7, Q8, R20 to R25 and R28, the rest works without them.

## Options, all empty

Parts are in [bom_options.csv](adapter/jlc/bom_options.csv).

| Fit | You get |
|---|---|
| nothing | J7, the row under J23, are test points: all the pins of J23 for a probe, or for the wires of a cable without the second plug. A 2.54 mm header fits too, for Dupont wires or another project |
| J8, Q6, R15, R16 and **D8** | a switch for 24 V up to 0.5 A on PB5: fan, light, relay. The load goes between `24V` and `OUT` |
| J8, Q6, R15, R16, **D9 and R17** | 5 V and data for a few WS2812 LEDs on PB5. Solder only three pins of J8, `24V` stays empty: a plug one pin off kills the first LED. **D8 or R17, never both** |

The firmware does not drive PB5 yet. The three small holes behind J5 are its unused pins 2, 4 and 8: RS485 -, RS485 + and AC fault. Ideas what to hang there: [I/O bible](../docs/BUDDY_IO_BIBLE.md).

## How it works

| Block | Parts | Why like this |
|---|---|---|
| signals | Q1 to Q3 BSS138, R1 to R6 | a transistor for a wire, no simpler shifter exists. It carries data both ways, so **all three point the same way**: source to the printer, the lower voltage is there. Whoever pulls his side to the ground opens it. Turned round, Q3 would let 4.4 V into the printer. The printer or the MMU may be off, the dead one gets 6 mA at most, in any order of switching on |
| data lights | C9, C10, D10 to D13, Q7, Q8, R20 to R25, R28 | a message empties a small capacitor, a transistor shorts the LED and it takes a while to fill up again. Each hangs on its line behind a resistor, so the data do not feel it. **Simulated on a PC**, too |
| noise | C4 to C8, R18, R19, R26, R27, small R5 and R6, ground vias around the lines | the motors of the printer spit into the cables. With a motor wire tied along all 0.8 m of the MMU cable every message still arrives, and the spike on the reset lasts 39 ns; 400 ns would reset the MMU, the original printer has 37. 100 Ω in front of every wire of the cable keep a power cable next to it from holding the reset. **Simulated on a PC**, `simulate_link.py` |
| 24 V in | F1, Q4, Q5 | resettable fuse 1.35 A and two transistors side by side: with plus and minus swapped in the jack they simply do not switch on. Switched on they are two tiny resistors, so they share the current by themselves even when one is weaker |
| 24 V switch | Q9, Q10, Q11, R8, R9, R29, C11, C12 | another pair, back to back with the first one, the same gate. Q11 opens them when the printer gives 3.3 V. C11 and C12 make it slow: the empty capacitors of the MMU take 0.8 A for a moment instead of over 30. **Simulated on a PC**, [numbers](../docs/FAILURE_MODES.md#current-at-switching-on) |
| spikes | D1 | sleeps up to 26 V, above some 30 V it sends the spike to the ground. A jack plugged in live makes one |
| 5.6 V, 0.7 A | U1, L1, D2, C1 to C3, R13, R14 | 7 mA at most for the level shifter, the rest for an older MMU without its own power board. Not 5 V: the fuse and the diode on the 5 V input of the MMU board take 0.6 V. The power board of the MMU3 makes 5.6 V too. Should the 5.6 V ever ring on a scope: 3.3 nF on top of R13 |

The printer pays for the 3.3 V side with 3 mA of the 50 mA J23 can give.

## Files

| File | What |
|---|---|
| [prevadec_spojitosti.pdf](adapter/prevadec_spojitosti.pdf) | the schematic to look at |
| `adapter/prevadec_spojitosti.kicad_pro` | the whole project, **KiCad 10** or newer. The schematic and the board are drawn by hand, these are the originals |
| `adapter/MINI_MMU.pretty` | own footprints: J2, J5, F1 from the datasheets, J4 and J6 for M4 screws, the test holes |
| `adapter/jlc/` | everything for the order |
| [cable-j23-one-plug.pdf](cable-j23-one-plug.pdf), [cable-j23.pdf](cable-j23.pdf) | drawings of the cable to J23 for whoever makes it: one plug and bare wires, or a plug on both ends |
| `make_fab.py` | **run it after every change of the schematic or the board**: checks both, the rules of JLCPCB and the pins of the connectors, then makes `adapter/jlc/` and the PDF |
| `simulate_link.py` | **run it after every change of the signal part or of 5V6**: messages, noise of a motor and of a power wire, reset, pin currents and both MMUs in SPICE, a minute. Reads the parts from the board, needs `ngspice` |
