# Wiring: MINI+ to MMU3

**TL;DR**

1. The MMU3 gets 24 V from its own **24 V 2 A** brick, or from the printer through a fused Y cable ([section 4](#4-24-v-from-the-printer)).
2. **Five wires** leave the Buddy board through **J23**: reset, TX, RX, 3.3 V and GND. A sixth one if you want LEDs.
3. Between the printer (3.3 V) and the MMU (5 V) sits the adapter board, [Převaděč spojitosti](../hardware/README.md). Never wire them directly.
4. J23 **pins 5 and 6 stay empty**. They belong to the memory with the printer's settings. Touch them and you are v prdeli.
5. Plug and unplug only with **both** supplies off.

> Not tested on real hardware yet. The pinouts come from the published files of board rev 1.0.0, the behaviour from a simulator. Newer board:
> [measure J23 first](BUDDY_IO_BIBLE.md#11-open-points).

```
 24 V 2 A brick ──► [J2 jack]                          ┌── CLIK-Mate cable (MK4) ──► MMU3
                       ADAPTER ── J5 ──────────────────┘
 Buddy J23 ── 1:1 ──► [J1]     ── J3 (5 pins) + J4 (24 V) ── MK3 cable ───────────► MMU3
                                   use one of the two, never both
```

## 1. Buddy board, J23

Molex MicroClasp, one row of 10 pins, 2.0 mm. **Pin 1 is next to the USB-A port.**
Mating parts: housing `51382-1000`, crimp terminals of the `56134` series.

| J23 pin | Signal | Direction | Adapter J1 |
|---|---|---|---|
| **1** | RESET of the MMU (PE0) | printer → MMU | 1 |
| 2 | LED data (PB5), optional | printer → LEDs | 2 (optional) |
| **3** | TX (PB6, USART1) | printer → MMU | 3 |
| **4** | RX (PB7, USART1) | MMU → printer | 4 |
| 5 | EEPROM clock | **leave empty** | **leave empty** |
| 6 | EEPROM data | **leave empty** | **leave empty** |
| **7** | +3.3 V, 50 mA at most | from the printer | 7 |
| 8 | the same as pin 7 | - | 8 (optional) |
| **9** | GND | - | 9 |
| 10 | GND | - | 10 (optional) |

The cable is **1:1**: J23 pin N goes to J1 pin N. J1 on the adapter is a JST XH, 2.5 mm, 10 pins.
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

**P1 has no GND.** The MMU gets its ground only through the 24 V cable, so the UART does not work without it.

## 3. Step by step

1. Switch off and unplug the printer. Open the cover of the electronics.
2. Look at the Buddy board near J23: the place **R83** should be empty. If there is a resistor, stop, it joins TX and RX.
3. Make the J23 cable. Beep every wire with a multimeter: 1-1, 3-3, 4-4, 7-7, 9-9, and nothing on 5 and 6.
4. Before you connect anything, plug the 24 V brick into the adapter alone and measure:

   | Where | Right | Wrong means |
   |---|---|---|
   | J4 pin 1 to 2 | 23 to 24 V | polarity of the brick, has to be plus in the middle |
   | J3 pin 1 to 4 | 4.8 to 5.2 V | do not connect the MMU, it would be cooked like a guláš |
   | J1 pin 7 to 9 | 0 V | there is a short between the two sides |

5. Unplug the brick. Connect J23, then the MMU with **one** of the two cables.
6. Plug in the brick (the MMU blinks), then switch on the printer.
7. MMU firmware has to be **exactly 3.0.4**. Flash it from PrusaSlicer through the micro-USB of the MMU.
8. On the printer: `Settings > MMU Unit > On`. It is off after the installation, the MINI is then a plain MINI.

## 4. 24 V from the printer

No second brick, one switch for everything. The budget is there: the MMU takes 5 to 15 W and only while it changes filament, when the bed merely keeps warm. Its
input fuse lets through 0.75 A, the brick of the MINI gives 6.25 A. On the MK2.7 the same thing works with a pile of amps left over.

```
J5 faston (+24 V, behind the power switch) ─┬─ back to where it was
                                            └─ [fuse 2 A slow, at most 5 cm from the faston] ── + ┐
M3 screw of the Buddy board (GND) ── ring terminal ───────────────────────────────────────────── − ┴─► jack J2 of the adapter
```

| Wire | From | Notes |
|---|---|---|
| +24 V | **J5** with a Y cable, faston 4.8 mm | J5 has **no fuse on the board**. Without your own fuse a short means a fire, not a red screen |
| +24 V, plan B | `HEAT BED` terminal P6, pin 2: both wires in one twin ferrule | already behind F1 (7.5 A) and always live. Keep your 2 A fuse anyway, the thin wire needs it |
| GND | ring terminal under one of the four M3 screws, they are plated and on GND | yes, you have to take the whole traktor apart for it |
| GND, plan B | J23 pins 9 **and** 10, both wires | electrically enough: 0.75 A over two 3 A contacts. But see below |

**Do not save on the ground.** If the only ground wire falls out while 24 V stays connected, the current looks for another way home and finds it through the
UART pins of the processor. That is a dead Buddy board. So: ring terminal for the power **and** GND in the J23 cable, two independent paths.

**5 V**: the full adapter makes it from the 24 V, nothing more to do. The LITE adapter (without U3) takes it from the filament sensor connector.
Its ground wire to the MMU goes from J4 pin 2 to the minus of the MMU supply, never forget that one:

| 5 V tap | How | Good for |
|---|---|---|
| **J9 pin 1** (`FILAMENT SENSOR`, GND is pin 3) | second crimp in the plug or a small Y | the logic of the MMU, about 100 mA. An old MMU without the power board too |
| JP1 pad 2, back side, above the USB-A | solder a wire. **Never join the two pads**, the other one is the 5 V of your PC | the same rail, the same limit |

Both end at the same converter of the Buddy board. Plan with 300 mA for everything you add, so no LED disco from there.

## 5. Questions that will come up

**Does the MMU need an external 24 V?** No. It is the cleanest way for the first tests, because nothing of the printer changes and an accident stays on the table.
For daily use the Y cable is nicer.

**Ground loop?** Not a problem here. With a separate brick the two grounds meet in one place (J23), the current of the MMU motors returns to its own brick. With the Y cable there
are two ground wires between the same two boards a few centimetres long; at 115200 Bd the UART does not care.

**The MMU3 has its own power board with 5 V. Two 5 V sources?** Fine. The +5 V input on P1 has a diode, the power board
cannot push current back to the adapter. An older MMU without that board simply lives from the 5 V of the adapter.

**What if only one of them is on?** Nothing burns. The adapter was drawn so that either side can be dead. With the
MMU off the printer reports that it does not answer; switch the MMU off in the menu and print as before.

**Which cable?** Whatever lies in your drawer. The MK3 cable: 5-pin plug to J3, two power wires to J4. The MK4 cable: J5.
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
