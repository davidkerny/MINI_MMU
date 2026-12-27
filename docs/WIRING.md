# Wiring: MINI or MINI+ to MMU3

**TL;DR**

1. The MMU3 gets 24 V from its own **24 V 2 A** brick, or from the printer through a fused wire ([section 4](#4-24-v-from-the-printer)).
2. **One cable leaves the Buddy board: J23** (reset, TX, RX, 3.3 V, GND). No 5 V, the adapter makes them from the 24 V.
3. Between the printer (3.3 V) and the MMU (5 V) sits the adapter board, [Převaděč spojitosti](../hardware/README.md). Never wire them directly.
4. J23 **pins 5 and 6 stay empty**. They belong to the memory with the printer's settings. Touch them and you are v prdeli.
5. Plug and unplug only with **both** supplies off.

> **At your own risk only**, without any warranty, nobody here is liable for any damage. [The whole of it](../README.md#mini_mmu).

> What breaks when: [FAILURE_MODES.md](FAILURE_MODES.md). Not tested on real hardware yet. The pinouts come from the published files of the Buddy board rev 1.0.0, the behaviour from a simulator. Newer Buddy board:
> [measure J23 first](BUDDY_IO_BIBLE.md#11-open-points).

```
 24 V 2 A brick ────────────► J2  ┐ one of
 24 V wires from the printer ► J6  ┘ the two         one of ┌ J5 ─────── MK4 cable ──► MMU3
                                        ADAPTER      the two └ J3 + J4 ── MK3 cable ──► MMU3
 Buddy J23 ── 1:1 ──────────► J23
```

## 1. Buddy board, J23

Molex MicroClasp, one row of 10 pins, 2.0 mm. **Pin 1 is next to the USB-A port.**
What plugs into it: [the cable](#the-cable-to-j23-without-crimping).

| J23 pin | Signal | Direction | Adapter J23, J7 |
|---|---|---|---|
| **1** | RESET of the MMU (PE0) | printer → MMU | 1 |
| 2 | PB5, free: LEDs, a switch, an input | the firmware does not use it yet | 2 (optional) |
| **3** | TX (PB6, USART1) | printer → MMU | 3 |
| **4** | RX (PB7, USART1) | MMU → printer | 4 |
| 5 | EEPROM clock | **leave empty** | **leave empty** |
| 6 | EEPROM data | **leave empty** | **leave empty** |
| **7** | +3.3 V, 50 mA at most | from the printer | 7 |
| 8 | the same as pin 7, for a cable that is the same from both ends | - | 8 (optional) |
| **9** | GND | - | 9 |
| 10 | GND | - | 10 (optional) |

The cable is **1:1**: pin N goes to pin N. **Both ends are the same connector, plug it in whichever way round.** The row of ten empty holes under J23 of the adapter is J7: the same pins on 2.54 mm, test points, or the place for a cable soldered straight in.

### The cable to J23, without crimping

Nobody sells this one off the shelf: Molex makes the ready cables (series 15136) with 2 to 8 pins only.

| | What to buy | Your work |
|---|---|---|
| **One plug and bare wires, the simplest** | [this drawing](../hardware/cable-j23-one-plug.pdf) for [LCSC](https://www.lcsc.com/help-center/custom-cables/submit-custom-cables-order), 20 cm | solder the wires into the holes of J7 on the adapter: white `PE0 RST`, blue `PB5`, green `PB6 TX`, yellow `PB7 RX`, red `3V3` twice, black `GND` twice. The adapter needs no J23 |
| **A plug on both ends** | [this drawing](../hardware/cable-j23.pdf) for the same LCSC, 20 cm | solder a Molex 55932-1010 into J23 of the adapter, the board comes without it. Then plug it in |
| **Click it together** | TME, Farnell or RS: two housings `51382-1000` and eight wires `79758-1002`, 30 cm with contacts on both ends | click the wires in, the same number on both ends: 1 to 4 and 7 to 10. No tools |
| **With all ten wires** | a cable with `51382-1000` on both ends, wired 1:1 | **first pull the wires 5 and 6 out of both plugs**, before it goes anywhere near the printer: a needle under the tongue of the contact, out it goes |

LCSC makes a single piece too, in 7 to 15 days.

**In one parcel with the boards?** They are two orders under one account, both in the same currency, and [LCSC sends them together](https://www.lcsc.com/help-center/ordering-quotation/combine-lcsc-jlcpcb-orders):

1. Let LCSC price the cable.
2. Order the boards at JLCPCB **to the warehouse of LCSC in Hong Kong**, the address is on that page. It cannot be changed after you pay.
3. Pay the cable at LCSC to your own address and tick the order of the boards as the one to combine. It is not there? Write to their support before you pay.

A combined order cannot be split again.

- **Where is 1?** Wires towards you, latch up: on the left. In J23 it sits next to the USB-A port. Do not count by a catalogue, some libraries have it the other way round.
- **Do not buy Dupont wires with 2.0 mm ends.** They look right and do not fit: J23 has ribs between the pins, higher than the pins (measured on the library models, not on the real thing).

Everything else about J23 is in the [I/O bible](BUDDY_IO_BIBLE.md#31-j23-free-expansion-connector).

## 2. MMU3

The MMU3 has a small **power board** plugged onto P1 and P2, the cable goes into its white connector. It makes 5 V from the 24 V, there is no 5 V wire in the cable.
An older MMU takes the cable straight into P1 and P2 and wants 5 V too. It gets 5.6 V from the pin `5V6`, the fuse and the diode on its input take 0.6 V.

| | MMU2S without the power board | MMU3, or an MMU2S with the power board |
|---|---|---|
| Cable | its own MMU2S cable, J3 + J4. The cables of the MMU3 do not fit it, they have another connector | the MK4 cable to J5, or the one for the MK3S+ to J3 + J4 |
| 5.6 V from | our board, through the blue wire | its power board, ours is not connected to it |
| Firmware inside | **flash 3.0.4 first**, the file is called `MMU2S_MMU3_FW3.0.4.hex` | 3.0.4 |
| VCC on the MMU board, computed | 5.0 V, worst case 4.1 to 5.6 V | 5.0 V, worst case 4.0 to 5.5 V |
| Messages both ways, reset | fine over the whole range, also with a motor along the cable | the same |

Simulated on a PC (`hardware/simulate_link.py`), nobody has measured it. On the 5.0 V of its original printer the MMU2S has about 4.4 V, that is where its driver errors come from.

The signal connector P1 on the MMU board (5 pins, 2.54 mm) and what comes to it:

| MMU P1 | Signal | Adapter J3 (MK3 cable) | Adapter J5 (MK4 cable) |
|---|---|---|---|
| 1 | +5 V in, only an older MMU needs it | 1 | 5 |
| 2 | RX of the MMU | 2 | 1 |
| 3 | TX of the MMU | 3 | 3 |
| 4 | not connected on the MMU | 4 (GND) | - |
| 5 | RESET, needs a 5 V edge | 5 | 6 |

**J3 are plain pins, a plug fits both ways: brown wire to `BROWN`, white and blue to the other end.**

> **The colours printed on the board only show which way round the plug goes.** They are not a pinout. White and blue sit in different pins in the cable of the MMU2S and in the one of the MMU3,
> so they do not have to match the print exactly, and that is fine. Do not move the wires in the plug. The signal is given by the pin, not by the colour.


| J3 pin | 5 RESET | 4 GND | 3 MMU TX | 2 MMU RX | 1 5V6, square |
|---|---|---|---|---|---|
| cable of the MMU2S | brown | empty | green | white | blue |
| cable of the MMU3 for the MK3S+ | brown | black | white | blue | empty |

From the photos of Prusa, [MMU2S](https://help.prusa3d.com/guide/6-electronics-and-mmu2s-unit-assembly_44728) and [MMU3](https://help.prusa3d.com/guide/1-preparation_689443). A meter beats colours.

The power connector P2 (4 pins):

| MMU P2 | Signal | Adapter J4 (MK3 cable) | Adapter J5 (MK4 cable) |
|---|---|---|---|
| 1, 2 | +24 V | 1 | 10, 12 |
| 3, 4 | GND | 2 | 7, 9, 11 |

**J4 and J6 are holes for M4 screws**, the power wires of the MK3 cable end in M4 forks:

1. Screw M4x8 from the top, fork under its head, nut from below. **Red to `+24V`, black to `GND`.**
2. The ends of the screws are live. Spacers under the board at least as long as the screws, nothing metal below.
3. With a brick in J2 the pads of J6 are live too: no screws there, tape over them.

**P1 has no GND.** The MMU gets its ground only through the 24 V cable, so the UART does not work without it.

## 3. Step by step

1. Switch off and unplug the printer. Open the cover of the electronics.
2. Look at the Buddy board near J23: the place **R83** should be empty. If there is a resistor, stop, it joins TX and RX.
3. Beep every wire of the J23 cable with a multimeter: 1-1, 2-2, 3-3, 4-4, 7-7, 8-8, 9-9, 10-10, and nothing on 5 and 6. **1 to 10 means a reversed cable: 3.3 V on the signals, do not plug it in.**
4. For this test join the pads `ALWAYS ON` on the adapter with a drop of solder, without them the 24 V waits for the printer. Plug the 24 V brick into the adapter **alone** and measure:

   | Where | Right | Wrong means |
   |---|---|---|
   | J4 `+24V` to `GND` | 23 to 24 V, `24V IN` and `24V OUT` are green | red `WRONG`: the brick has plus outside and the protection has just earned its keep. Only `24V IN`: `ALWAYS ON` is not joined, or a short and the fuse is hot |
   | J3 pins 1, 2 and 5 to 4 | 5.4 to 5.9 V, `MMU 5V6` is green | do not connect anything, look at U1, R13 and R14 |
   | J23 of the adapter, pins 1, 3, 4 and 7 to 9 | under 0.5 V | there is a short between the two sides |

5. Unplug the brick and suck the solder off `ALWAYS ON`, the factory setting `WITH MINI` switches the MMU together with the printer. ([Or leave it](../hardware/README.md#who-switches-the-mmu-on).) Connect J23 of the printer, no MMU yet. Switch on the printer, then the brick, and measure:

   | Where | Right | Wrong means |
   |---|---|---|
   | J3 pins 2 and 5 to 4 | still the same | the cable to J23 is the other way round, or a level shifter does not work |
   | J23 of the adapter, pin 7 to 9 | 3.2 to 3.4 V, `MINI 3V3` is yellow | do not go on |
   | J4 `+24V` to `GND` | 23 to 24 V, `24V OUT` is green, and dark again with the printer off | look at the pads `WITH MINI`, Q9 to Q11 |

6. Everything off. Connect the MMU with **one** of the two cables:

   | Cable | Where |
   |---|---|
   | `MMU MK4 CABLE`, one plug | J5. On the xBuddy board this connector is called J6. **J6 of the adapter is the 24 V input** |
   | `MMU MK3S CABLE`, a small plug and two forks | the plug on J3, **brown wire to `BROWN`**, white and blue may be one pin off the print, [that is fine](#2-mmu3). The forks under M4 screws in J4, **red to `+24V`, black to `GND`**: without them the MMU has neither power nor ground |

   First the plug into J2, then the brick into the mains, it spares the parts the current shock. Switch on the printer, the MMU blinks.
   An MMU without the power board: measure VCC on its ICSP connector P5, pin 2 to 6. **4.6 to 5.4 V** is right. Under 4.6 suspect the fuse F1 of the MMU, over 5.5 stop and look at our R13 and R14.
7. The firmware inside the MMU has to be the official one, **exactly 3.0.4**. Flash it from PrusaSlicer through the micro-USB of the MMU.
   With another one, also with the 1.0.x an old MMU2S came with, the printer says `MMU FW UPDATE NEEDED`.
8. On the printer with [our firmware](../README.md#try-it): `Settings > MMU Unit > On`. It is off after the installation, the MINI is then a plain MINI. The original firmware does not know the MMU.

J8, marked `OPTIONAL` on the adapter, stays empty, [what it is for](../hardware/README.md#options-all-empty). Pins 2, 4 and 8 of J5 are not used, they end in the three small holes next to it. Nothing goes there.

## 4. 24 V from the printer

No second brick, one switch for everything. The budget is there: the MMU takes 5 to 15 W and only while it changes filament, when the bed merely keeps warm. Its
input fuse lets through 0.75 A, the brick of the MINI gives 6.25 A.

```
J5 faston of the Buddy board (+24 V, behind the power switch) ─┬─ back to where it was
                                                               └─ [fuse 2 A slow, at most 5 cm from the faston] ─► J6 +24V
M3 screw of the Buddy board (GND) ── ring terminal ────────────────────────────────────────────────────────► J6 GND
```

J6 are two holes for M4 screws like J4, put M4 rings or forks on the wires. **Nothing in the jack J2 then**, one 24 V source only. Before you plug in the cable to J23, measure
+24 V and GND at J6: with the two swapped the current goes through the J23 cable.

| Wire | From | Notes |
|---|---|---|
| +24 V | **J5 of the Buddy board** with a Y cable, faston 4.8 mm | it has **no fuse on the board**. Without your own fuse a short means a fire, not a red screen |
| +24 V, plan B | `HEAT BED` terminal P6, pin 2: both wires in one twin ferrule | already behind F1 (7.5 A) and always live. Keep your 2 A fuse anyway, the thin wire needs it |
| GND | ring terminal under one of the four M3 screws, they are plated and on GND | yes, you have to take the whole traktor apart for it |
| GND, plan B | J23 pins 9 **and** 10, both wires | electrically enough: 0.75 A over two 3 A contacts. But see below |

**Do not save on the ground.** If the only ground wire falls out while 24 V stays connected, the current looks for another way home and finds it through the
UART pins of the processor. That is a dead Buddy board. So: ring terminal for the power **and** GND in the J23 cable, two independent paths.

## 5. Questions that will come up

**Does the MMU need an external 24 V?** No. It is the cleanest way for the first tests, because nothing of the printer changes and an accident stays on the table.
For daily use the wires from the printer are nicer.

**Ground loop?** Not a problem here. With a separate brick the two grounds meet in one place (J23), the current of the MMU motors returns to its own brick. With 24 V from the printer there
are two ground wires between the same two boards a few centimetres long; at 115200 Bd the UART does not care.

**Noise from the motors?** The adapter filters it, in the simulation it holds even with a motor wire tied along the whole cable. Help it anyway: keep both cables away from the cables of the motors, of the bed and of the heater, J23 no longer than 30 cm.
The signal cable of the MK3S has no ground, so tie it to its two power wires.

**And 5 V?** The adapter makes 5.6 V from the 24 V: 7 mA at most for its level shifter, the rest for an older MMU without the power board, that one takes about 0.15 A. The MMU3 does not touch them,
its power board has a converter of its own.

**Plus and minus swapped?** In the jack J2 nothing happens, the adapter does not let the current through and lights the red `WRONG`. At J6 it is a short through the ground of the printer and only the 2 A fuse at the printer end
saves the J23 cable. At the MMU connectors nothing helps. So measure first, plug in later.

**When does the MMU go on?** Together with the printer, the pads `WITH MINI` do it. The 24 V brick may stay in the wall. [Other ways](../hardware/README.md#who-switches-the-mmu-on).

**What if only one of them is on?** Nothing burns, and the order of switching on does not matter: an MMU that wakes up later connects by itself. With the
MMU off the tile `Filament` is grey and the first toolchange says `MMU NOT RESPONDING`; switch `MMU Unit` off in the menu and print as before.

**And if I just connect it by the colours and look what happens?** That is how Pepa Cajzl from Prague does it. He says the smoke was a feature. We say: měř, vole.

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
