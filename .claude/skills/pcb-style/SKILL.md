---
name: pcb-style
description: >-
  How SH places parts, routes tracks and shields signals on a two-layer KiCad board, measured on SH's own boards, and how to change such a board without spoiling it. Use it whenever you touch a board
  that SH placed or routed (Převaděč spojitosti and whatever comes after it), when you draw a new one that should look the same, when parts or connectors have to move, when somebody worries about their routing,
  or when data lines run next to motors and 24 V and have to survive it.
---

# PCB the way SH does it

General rules (track widths, thermal pads, buck converters) are in `pcb-layout-design`, the check before an order in `pcba-review`. Here is only SH's way and what those two do not know.

## 1. The board of SH is not yours

1. Work in a copy. The board in the repository changes only after SH has seen the picture and said yes.
2. **Move, do not redraw.** A connector moves together with its tracks, vias, test points and texts, all by the same step. New tracks only join the moved block with the rest.
3. Do not touch what nobody asked about. Read the geometry of the board first: rows, pitches, ends of tracks, free places.
4. Prove it: `scripts/board_diff.py before.kicad_pcb after.kicad_pcb` lists every part, track and via that moved. Whatever is on the list and was not asked for goes back.
5. Cosmetics belong to SH: silkscreen and vias under it are no reason to change anything.
   Texts that have to move: height and width stay equal, never squeeze a text to make it fit, make room instead. Labels in the KiCad font, big titles in Helvetica, Arial and its copies never. A computer without the font swaps it quietly: use the shapes stored in the board (`render_cache`).
   Decorations go beside the board, SH places them.

## 2. Placing

| What | How |
|---|---|
| small parts | straight rows, 0805 upright, 2.3 mm from one to the next, 2.6 mm if the reference has to fit between them. Pads of one net lie side by side, so the row needs almost no tracks |
| the same function | the same drawing every time: three level shifters are three equal columns, two lights are one block used twice |
| filter of a line | in the order of the current: transistor, resistor, capacitor, resistor, connector. The last resistor is the last thing before the cable |
| lights | in pairs at the edge, best in a corner turned by 45°, next to the connector they speak about. The full name right next to each one, `MMU DATA`, not only `DATA`. Their circuits sit in rows next to the group |
| making room | the old rows move aside as one block and the new circuit gets its own rows. Never squeeze new parts into the gaps, it ends as a crammed mess |
| input capacitor | at the input connector, but behind the fuse and the protection against wrong polarity |
| capacitor of a supply that leaves on a cable | right in front of the connector, the track runs through its pad, a ground via next to the other pad |
| test points | at the pin they belong to, not in a field somewhere |
| big things | connectors in line with each other, screw holes and pads under each other. What stands at a slanted edge of a power area is turned by 45° too |
| references | 0.7 mm, in a line under the row; name of a pin right above the pin, turned along the track |

## 3. Tracks

- Signals 0.3 mm, feeds of lights 0.2 mm, only 0°, 45° and 90°. They run straight down from pin to pin in columns and end exactly in the middle of a pad.
- The front carries tracks, the back is ground. A track on the back is short and only crosses something. Never cut the ground under a data line lengthwise.
- Power is an area, not a track: 24 V as a polygon above the ground, 0.3 mm of space on the front and 0.5 mm on the back, on both sides under the screw pads.
- Pads in the ground area have thermal reliefs, somebody will solder there by hand. No via in a pad or touching it.

## 4. Ground and noise

The MMU lives between stepper motors and a 24 V heater. That is what broke its communication, not the speed: 115200 is slow.

- Ground vias in pairs on both sides of every data and reset line, every 3 to 4 mm, 0.8/0.4 mm (0.6/0.3 mm where there is no space). Between RX and TX there is always ground.
- A signal that changes the side has a ground via within 2 mm, otherwise its return current takes a walk.
- The second part of `board_diff.py` lists the places where that is missing.
- No via under a QR code on the other side. Read the code from the rendered picture afterwards.
- Look at both sides before you add a via. KiCad quietly gives a via the net of the track it touches on the other side, DRC then says only `via_dangling`.
- **Every line that goes to a cable ends with 100 Ω**, after the capacitor. A capacitor straight on the cable rings with it: a 24 V wire next to the cable held the reset low for 3.7 µs, with 100 Ω for 0.12 µs (simulated).
- A bigger capacitor is not better: over 1 nF the edges of the data suffer and long spikes come through anyway.
- **Nothing heavy on a data line.** A MOSFET has about 1 nF between its pins. A light, a sensor, anything extra gets its own resistor of 1 kΩ or more between the line and itself.
- A capacitor behind a pin of a processor without a resistor doubles the peak current of that pin. Look at the current too, not only at the voltage.
- Simulate it from the values of the drawn board, with the worst parts of the datasheets, and compare with the state before the change. Say "simulated", it is not an oscilloscope.

## 5. Steps

1. Read the board, measure rows and tracks, decide where the block goes. Check the parts before drawing: JLCPCB has LEDs without the extra fee only in red, yellow, green and white.
2. Schematic first: ERC, then the netlist of every changed net by eye.
3. Move the block, join it, place the new parts, move the ground vias along. Refill the areas.
4. DRC with `--schematic-parity`: 0 errors, 0 unconnected, 0 differences. Read what the remaining warnings say.
5. `board_diff.py`, then a picture of each side in colours by nets: slots in the ground are visible at once, in a render they are not.
6. Files for the order and their check, simulation again from the finished board.
7. Picture and the project to SH, in two sentences: what moved and what did not. The repository only after a yes.

`board_diff.py` needs the Python of KiCad (`pcbnew`), version 9 or 10.
