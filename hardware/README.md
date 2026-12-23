# Adapter board

_Looking for the printed filament sensor? The part is in [extruder-sensor/](extruder-sensor/), how to build it in [docs/FILAMENT_SENSOR.md](../docs/FILAMENT_SENSOR.md)._

Sits between the Buddy board of the MINI (3.3 V, J23) and the MMU3 (5 V and 24 V). Three jobs: shift the UART,
make 5 V from 24 V, be the place where all the cables meet. No processor, no firmware, nothing to go mental.

**State: schematic done, netlist checked by a script, reviewed once, PCB not routed, nothing built or measured.**

| File | What |
|---|---|
| [mini_mmu_adapter.pdf](adapter/mini_mmu_adapter.pdf) | the schematic to look at |
| `adapter/mini_mmu_adapter.kicad_sch` | KiCad 7 or newer, open this one to route the board |
| [bom_jlc.csv](adapter/bom_jlc.csv) | parts with LCSC numbers for the assembly at JLC |
| `adapter/MINI_MMU.pretty` | the footprint of J5, KiCad has none |
| `make_schematic.py` | generates all of the above and compares the netlist with the expected one |

**One board, two builds:**

| | FULL | LITE, for experiments |
|---|---|---|
| Fit | everything except J7 | J1, J3, J4, J7, U1, U2, R1 to R7, R10, C6, C7 |
| 24 V for the MMU | jack J2: own brick, or a Y cable from the printer | goes straight to the MMU, not through this board |
| Ground of the MMU | in the MMU cable | **a wire from J4 pin 2 to the minus of the MMU supply.** Without it the UART does not work |
| 5 V | made here by U3 | from J9 of the Buddy board to **J7** |
| Price | a few euro more | a piece of perfboard would do |

Never connect J7 when U3 is fitted.

Wiring and pinouts of the cables: [docs/WIRING.md](../docs/WIRING.md).

## How it works

| Block | Parts | Why like this |
|---|---|---|
| printer → MMU | U1 74AHCT125 at 5 V | 3.3 V is a valid high for AHCT inputs. The output drives RESET with a full 5 V edge, which the MMU needs, its reset input is AC-coupled |
| MMU → printer | U2 74LVC1G17 at 3.3 V **from the printer** | input takes 5 V. With the printer off the chip is off as well and lets nothing through to the processor |
| idle levels | R1, R2, R7 | the processor lets its pins float until the firmware runs, the pull-ups hold reset and TX high meanwhile. With the printer off both lines go low: the MMU restarts once and then waits |
| input | J2, F1, D1, D2 | resettable fuse 2 A, reverse polarity, spikes from the motors |
| 5 V | U3 XL1509-5.0, L1, D3, C3, C4 | good for 1 A and more, the MMU logic needs about 100 mA. Cheap as a rohlík |
| LEDs | D4 red, D5 green | printer is on, MMU supply is on |
| status light | U1 gate C, R11, J6 | 5 V data for WS2812 LEDs from PB5, up to 8 pieces. The hardware is ready, the **firmware does not drive it yet** |

The printer pays only for the 3.3 V side: two pull-ups, one gate and a LED, about 2 mA of the 50 mA J23 can give.

## Before you send it to JLC

1. **J5 (CLIK-Mate 503148-1290) is not at LCSC.** Buy it elsewhere (RS, Arrow) and solder it by hand, or leave it out and use the MK3 cable with J3 and J4.
   The pads come from the 3D model of Molex, the pin order from J6 of the xBuddy. Two other libraries and a Prusa XL board probed with a meter
   say the same. The xBuddy has the standing sister, 503154-1290, the cable fits both. **Beep the whole cable before an MMU meets it, there are 24 V in it.**
2. The pads and pin numbers of J2, J4, L1, F1, U2 and U3 were compared with the datasheets on 2026-12-23, they fit. J4 is a different brand than its footprint, the hole of 1.4 mm
   and the pitch are the same.
3. Every LCSC number in [bom_jlc.csv](adapter/bom_jlc.csv) was opened at LCSC on 2026-12-23: right part, right package, at least 600 pieces there. JLC has its own stock and stock changes
   daily, the column `MPN` says what to replace. The file lists the FULL build, the column `LITE` says what stays in the LITE one.
   Replacing C1, C3, C4? Take a low impedance type, they sit in a switching supply. The first choice was an ordinary one with half the ripple current.
4. J3, J6 and J7 have no LCSC number, any 2.54 mm pin header will do.
5. On the first board load the 5 V with 0.5 A and look at it with a scope. The capacitors are smaller than in the reference circuit of the XL1509,
   which is made for 2 A.

## Routing notes

- 24 V and its GND: at least 2 mm wide, short, from J2 through F1 and D1 to J4 and J5.
- C2 right at pins 1 and 5 of U3. Keep the loop U3 pin 2 - D3 - C1 small, that is where the noise lives.
- L1 away from U2. The feedback track (U3 pin 3) goes to C4, not to the inductor pad.
- Copper under U3 pins 5 to 8, it is the heatsink.
- C6 next to U1 pin 14, C7 next to U2 pin 5.
- Ground plane on the bottom without cuts. One ground, no split.
- Write pin 1 and the pin names of J1, J3 and J4 on the silkscreen. A swapped plug at 24 V is a one-time experience.
