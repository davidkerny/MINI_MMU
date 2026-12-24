# Wiring: MINI+ to MMU3

**TL;DR**

1. The MMU3 gets 24 V from its own **24 V 2 A** brick, or from the printer through a fused wire ([section 4](#4-24-v-from-the-printer)).
2. **One cable leaves the Buddy board: J23** (reset, TX, RX, 3.3 V, GND). An adapter without its own 5 V needs J9 too.
3. Between the printer (3.3 V) and the MMU (5 V) sits the adapter board, [Převaděč spojitosti](../hardware/README.md). Never wire them directly.
4. J23 **pins 5 and 6 stay empty**. They belong to the memory with the printer's settings. Touch them and you are v prdeli.
5. Plug and unplug only with **both** supplies off.

> Not tested on real hardware yet. The pinouts come from the published files of board rev 1.0.0, the behaviour from a simulator. Newer board:
> [measure J23 first](BUDDY_IO_BIBLE.md#11-open-points).

```
 24 V 2 A brick ────────────► J2  ┐ one of
 24 V wires from the printer ► J10 ┘ the two         one of ┌ J5 ─────── MK4 cable ──► MMU3
                                        ADAPTER      the two └ J3 + J4 ── MK3 cable ──► MMU3
 Buddy J23 ── 1:1 ──────────► J1
 Buddy J9 ─── 1:1 ──────────► J7  ┐ only for an adapter
 filament sensor ───────────► J8  ┘ without its own 5 V
```

## 1. Buddy board, J23

Molex MicroClasp, one row of 10 pins, 2.0 mm. **Pin 1 is next to the USB-A port.**
What plugs into it: [the cable](#the-cable-to-j23-without-crimping).

| J23 pin | Signal | Direction | Adapter J1, J11 |
|---|---|---|---|
| **1** | RESET of the MMU (PE0) | printer → MMU | 1 |
| 2 | PB5, free: LEDs, a switch, an input | the firmware does not use it yet | 2 (optional) |
| **3** | TX (PB6, USART1) | printer → MMU | 3 |
| **4** | RX (PB7, USART1) | MMU → printer | 4 |
| 5 | EEPROM clock | **leave empty** | **leave empty** |
| 6 | EEPROM data | **leave empty** | **leave empty** |
| **7** | +3.3 V, 50 mA at most | from the printer | 7 |
| 8 | the same as pin 7 | - | 8 (optional) |
| **9** | GND | - | 9 |
| 10 | GND | - | 10 (optional) |

The cable is **1:1**: J23 pin N goes to J1 pin N. J1 on the adapter is a JST XH, 2.5 mm, 10 pins. J11 next to it has the same pins on 2.54 mm, for Dupont wires.

**J9, the filament sensor connector** (2.54 mm): 1 = +5 V, 2 = signal, 3 = GND. **With [its own 5 V](../hardware/README.md#where-the-5-v-come-from) on the adapter leave J9 alone, the sensor stays in it.**
Without it three common Dupont wires go 1:1 from J9 to J7 and the sensor to J8. The signal only passes through, the adapter borrows the 5 V. J3, J7 and J8 are plain pins, a plug fits both ways:
compare the names on the board, +5 V is the square pad.

### The cable to J23, without crimping

| | What to buy | Your work |
|---|---|---|
| **Ready-made** | [the drawing](../hardware/cable-j23.pdf) for [LCSC](https://www.lcsc.com/help-center/custom-cables/submit-custom-cables-order). They make a single piece too, answer with a price within 24 hours, and the cable can [travel with the boards](https://www.lcsc.com/help-center/ordering-quotation/combine-lcsc-jlcpcb-orders) | upload the drawing, plug it in |
| **Half-ready, from the EU** | TME: housing `MX-51382-1000` and three wires `MX-79758-1002`, 30 cm with contacts on both ends, about 6 $ | cut the wires in the middle, click the six ends into the housing (1, 3, 4, 7, 9, 10), solder the bare ends into the holes of J11 |

- **Where is 1?** Wires towards you, latch up: on the left. In J23 it sits next to the USB-A port. Do not count by a catalogue, some libraries have it the other way round.
- **Do not buy Dupont wires with 2.0 mm ends.** They look right and do not fit: J23 has ribs between the pins, higher than the pins (measured on the library models, not on the real thing).

Everything else about J23 is in the [I/O bible](BUDDY_IO_BIBLE.md#31-j23-free-expansion-connector).

## 2. MMU3

The signal connector P1 on the MMU board (5 pins, 2.54 mm) and what comes to it:

| MMU P1 | Signal | Adapter J3 (MK3 cable) | Adapter J5 (MK4 cable) |
|---|---|---|---|
| 1 | +5 V in | 1 | 5 |
| 2 | RX of the MMU | 2 | 1 |
| 3 | TX of the MMU | 3 | 3 |
| 4 | not connected on the MMU | 4 (GND) | - |
| 5 | RESET, needs a 5 V edge | 5 | 6 |

The power connector P2 (4 pins):

| MMU P2 | Signal | Adapter J4 (MK3 cable) | Adapter J5 (MK4 cable) |
|---|---|---|---|
| 1, 2 | +24 V | 1 | 10, 12 |
| 3, 4 | GND | 2 | 7, 9, 11 |

**J4 and J10 are holes for M4 screws**, the power wires of the MK3 cable end in M4 forks:

1. Screw M4x8 from the top, fork under its head, nut from below. **Red to `+24V`, black to `GND`.**
2. The ends of the screws are live. Spacers under the board at least as long as the screws, nothing metal below.
3. With a brick in J2 the pads of J10 are live too: no screws there, tape over them.

**P1 has no GND.** The MMU gets its ground only through the 24 V cable, so the UART does not work without it.

## 3. Step by step

1. Switch off and unplug the printer. Open the cover of the electronics.
2. Look at the Buddy board near J23: the place **R83** should be empty. If there is a resistor, stop, it joins TX and RX.
3. Beep every wire of the J23 cable with a multimeter: 1-1, 3-3, 4-4, 7-7, 9-9, 10-10, and nothing on 5 and 6. The J9 cable, if you need it: 1-1, 2-2, 3-3.
4. Plug the 24 V brick into the adapter **alone** and measure:

   | Where | Right | Wrong means |
   |---|---|---|
   | J4 `+24V` to `GND` | 23 to 24 V, D2 is red | 0 V: the brick has plus outside and the protection has just earned its keep. Or a short, the fuse is hot |
   | J3 pin 1 to 4 | own 5 V: 4.8 to 5.2 V, D3 is green. 5 V from the printer: 0 V | do not connect anything, look for a short |
   | J1 pins 1, 3, 4 and 7 to 9 | 0 V | there is a short between the two sides |

5. Unplug the brick. Connect J23 of the printer (without the own 5 V also J9, and the sensor to J8), no MMU yet. Switch on the printer, then the brick, and measure:

   | Where | Right | Wrong means |
   |---|---|---|
   | J3 pin 1 to 4 | 4.8 to 5.2 V, D3 is green | R17 and R18 both missing, or J7 not connected |
   | J3 pins 2 and 5 to 4 | about 5 V | a level shifter does not work, J1 not connected |
   | J1 pin 7 to 9 | 3.2 to 3.4 V | do not go on |

6. Everything off. Connect the MMU with **one** of the two cables. First the plug into J2, then the brick into the mains, it spares the parts the current shock. The MMU blinks, switch on
   the printer.
7. MMU firmware has to be **exactly 3.0.4**. Flash it from PrusaSlicer through the micro-USB of the MMU.
8. On the printer: `Settings > MMU Unit > On`. It is off after the installation, the MINI is then a plain MINI.

## 4. 24 V from the printer

No second brick, one switch for everything. The budget is there: the MMU takes 5 to 15 W and only while it changes filament, when the bed merely keeps warm. Its
input fuse lets through 0.75 A, the brick of the MINI gives 6.25 A. On the MK2.7 the same thing works with a pile of amps left over.

```
J5 faston of the Buddy board (+24 V, behind the power switch) ─┬─ back to where it was
                                                               └─ [fuse 2 A slow, at most 5 cm from the faston] ─► J10 +24V
M3 screw of the Buddy board (GND) ── ring terminal ────────────────────────────────────────────────────────► J10 GND
```

J10 are two holes for M4 screws like J4, put M4 rings or forks on the wires. **Nothing in the jack J2 then**, one 24 V source only. Before J1 gets its cable, measure
+24 V and GND at J10: with the two swapped the current goes through the J23 cable.

| Wire | From | Notes |
|---|---|---|
| +24 V | **J5 of the Buddy board** with a Y cable, faston 4.8 mm | it has **no fuse on the board**. Without your own fuse a short means a fire, not a red screen |
| +24 V, plan B | `HEAT BED` terminal P6, pin 2: both wires in one twin ferrule | already behind F1 (7.5 A) and always live. Keep your 2 A fuse anyway, the thin wire needs it |
| GND | ring terminal under one of the four M3 screws, they are plated and on GND | yes, you have to take the whole traktor apart for it |
| GND, plan B | J23 pins 9 **and** 10, both wires | electrically enough: 0.75 A over two 3 A contacts. But see below |

**Do not save on the ground.** If the only ground wire falls out while 24 V stays connected, the current looks for another way home and finds it through the
UART pins of the processor. That is a dead Buddy board. So: ring terminal for the power **and** GND in the J23 cable, two independent paths.

**5 V** for an adapter without its own come from the printer too, through J9 and J7 ([section 1](#1-buddy-board-j23)). Another place with the same 5 V: JP1 pad 2 on the back of the Buddy board, above the USB-A.
**Never join the two pads there**, the other one is the 5 V of your PC. Both end at the same converter, plan with 300 mA for everything you add, so no LED disco from there.
The adapter takes less than 10 mA, an old MMU without its power board about 100 mA more.

## 5. Questions that will come up

**Does the MMU need an external 24 V?** No. It is the cleanest way for the first tests, because nothing of the printer changes and an accident stays on the table.
For daily use the wires from the printer are nicer.

**Ground loop?** Not a problem here. With a separate brick the two grounds meet in one place (J23), the current of the MMU motors returns to its own brick. With 24 V from the printer there
are two ground wires between the same two boards a few centimetres long; at 115200 Bd the UART does not care.

**The MMU3 has its own power board with 5 V. Two 5 V sources?** Fine. The +5 V input on P1 has a diode, the power board
cannot push current back to the adapter. An older MMU without that board simply lives from the 5 V that come through the adapter.

**Plus and minus swapped?** In the jack J2 nothing happens, the adapter does not let the current through. At J10 it is a short through the ground of the printer and only the 2 A fuse at the printer end
saves the J23 cable. At the MMU connectors nothing helps. So measure first, plug in later.

**What if only one of them is on?** Nothing burns. The adapter was drawn so that either side can be dead. With the
MMU off the printer reports that it does not answer; switch the MMU off in the menu and print as before.

**Which cable?** Whatever lies in your drawer. The MK3 cable: 5-pin plug to J3, two forks under the screws of J4. The MK4 cable: J5.
Colours of the MK4 cable on the photos of Prusa: 1 white, 3 green, 6 brown, 7, 9 and 11 black, 10 and 12 red, the rest is empty. A meter beats colours.

## 6. No adapter board yet?

For the first tests on the table a common 4-channel BSS138 level shifter does the job:

```
J23.7 +3V3 ─────────────► LV            HV ◄──────── +5 V (MMU power board, or J9.1)
J23.3 TX   ─[1k]────────► LV1 <─> HV1 ─────────────► P1.2 RX
J23.4 RX   ─[1k]────────  LV2 <─> HV2 ◄───────────── P1.3 TX
J23.1      ─[1k]────────► LV3 <─> HV3 ─────────────► P1.5 RESET
J23.9 GND  ─────────────► GND ─────────────────────── GND of the MMU
24 V ─────[fuse 2 A]────► P2.1 or P2.2, minus to P2.3 or P2.4
J9.1 +5 V ──────────────► P1.1, and to HV of the shifter     only for an MMU without its power board
```

Good for a test, not for a printer that should run overnight.
