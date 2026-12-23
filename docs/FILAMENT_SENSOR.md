# Filament sensor in the extruder

**TL;DR:** the sensor on the PTFE tube, with which Prusa blessed the MINI, says "there is filament somewhere in a hose". The MMU needs to know
"the gears **hold** the filament and **can move it**". **One printed part** moves the same sensor to the gears, like on the MK3S and MK4 with an MMU.
Nothing to buy, nothing on the extruder gets unscrewed, a screw sets it.

> State: drawn, checked against the CAD of the original extruder (nothing collides, the light gets covered and uncovered) and sliced. **Not printed yet, never been on a real extruder.**
> The firmware is ready for it and tested in the simulator.

<img src="img/sensor.png" width="800" alt="Left: the sensor in the lower left corner of the extruder. Right: the same from behind, the finger leans on the tension screw and its blade sits in the light gate">

A filament opens the gears and the tension screw of the idler slides 3 mm into the extruder. The finger leans on the head of that screw, follows it
and pulls its blade out of the light gate. That is all.

## What you need

| Part | Where to get it |
|---|---|
| [extruder-sensor.stl](../hardware/extruder-sensor/extruder-sensor.stl) | print it the way it lies, no supports, 0.2 mm, 4 perimeters: 5 g, 35 minutes. **Black PETG**, infrared light goes through the pretty colours |
| IR board with its cable, screw M2x8 | the original sensor on the tube |
| 2 screws M3x12 | the same place, they hold its cover |

Source: [extruder-sensor.scad](../hardware/extruder-sensor/extruder-sensor.scad), after a change of it run [check.py](../hardware/extruder-sensor/check.py).

## Putting it together

Filament out, printer off. Tension screw of the idler [as Prusa wants it](https://help.prusa3d.com/article/idler-screw-tension_177367): head flush with the plastic.

1. IR board to the seat with the M2x8: cable up, light gate towards the finger, the blade of the finger inside the gate. Leave the cable plugged in,
   pushing it in later could break the spring of the seat.
2. First M3x12 from the left into the block above the seat, until its tip looks out on the other side. It cuts its own thread. This is the calibration screw.
3. Put the part from the left into the lower left corner of the extruder: finger on the head of the tension screw, rib in the corner, block flat on the front.
4. Second M3x12 from the front through the block. It goes a bit askew into the hole with the lower mounting screw and wedges itself there.
   Tighten it until the part sits firmly. Loose after a year? A bit more.
5. Cable to J9 as before, with a loop, so that it does not pull at the board. It is 40 cm long: try it with the extruder all the way up.

The tube from the MMU is another job. It goes 28 mm deep into the extruder in place of the original one and the screw that clamps it is on the back, so the extruder has to come
off: two screws M3x25 from the front, top left (it holds the inspection door as well) and bottom left. The top right one is the axis of the idler, leave it alone. Do it before the sensor.

## Setting it

1. `Info > Sensor Info`, no filament in the extruder.
2. Turn the calibration screw **clockwise until the display changes from `NINS` to `INS`**.
3. Turn it **back by one and a half turns**. One turn = 1 mm of the tension screw and a filament moves that one by 3 mm, so this is the middle.
4. Check: `Control > Calibrations & Tests > Filament Sensor Calibration`. The gears turn empty first and the sensor has to stay off. Then they grab the filament you push in,
   through the tube or without it, and turn there and back, the sensor has to stay on. If they pull it in, the display does not change and the filament comes out again
   after 5 cm, the sensor does not see it: another half a turn clockwise.

Changed the tension of the idler? Set the sensor again. The key for the tension screw goes through the hole in the finger.

## Why bother

| | Sensor on the tube (stock MINI+) | Sensor at the gears |
|---|---|---|
| Says that | filament passed a point far in front of the gears | the gears hold the filament |
| Blind path before the gears | about 165 mm, the MMU pushes by guess | none |
| Filament did not reach the gears | found out when the print is in the air | found out at once, the MMU stops and shouts |
| Filament stuck on the way to the hotend, the gears grind it | nobody knows, **empty layers** | found out before the print goes on |
| Filament broken inside the tube after unloading | sensor lies "all clear" or "still there" by luck | says what is in the extruder |

## Wiring

Connector **J9** on the Buddy board (silk `FILAMENT SENSOR`), the same as now:

| J9 | Signal | Sensor |
|---|---|---|
| 1 | +5 V | supply |
| 2 | signal, PB4 | transistor to GND and a 10k pull-up to 5 V in the sensor |
| 3 | GND | GND |

| Signal | The printer reads |
|---|---|
| about 5 V, light passes | **filament** |
| pulled to GND, light blocked | no filament |
| nothing connected | sensor not connected, the firmware finds out by itself |

Whatever breaks or falls off lets the light through: the printer sees a filament that is not there and the MMU stops with an error. It does not print air.

**The chimney of the MK3S and MK3.5 does it the other way round**, a plain copy of its lever will say "filament" when there is none.
A plain microswitch works as well: switch between signal and GND, **closed without filament**, plus 10k from the signal to +5 V.

## Firmware

1. The first `Settings > MMU Unit > On` asks whether the sensor watches the extruder gears. `YES` = 0 mm, `NO` = 165 mm, the original place on the tube.
   Anything else: `Settings > Hardware > MMU > Sensor-Gears`, the distance from the point where the sensor switches to the middle of the gears, 0 to 220 mm.
   **Do not leave 0 there with the sensor on the tube:** it sees the filament all the time and every check below passes in vain.
2. `Front PTFE Length`: length of the tube from the MMU to the **sensor**.
3. `Gears-Nozzle` stays as it is, the tube to the hotend has not moved.

**With 0 the printer proves every load**, the same way as the MK3S with an MMU3, only through a longer tube: it pushes the filament to 35 mm from the nozzle and pulls
it all the way back to the gears. A bad tip or a string that got stuck, gears that slipped and ground it: the filament comes back shorter, leaves the gears
and the sensor lets go. The printer unloads and tries again, three times, with the cutter on the MMU cuts the tip before the last one. Then it asks for help.
It takes 9 s in every toolchange. When the gears do not let go during unloading, the MMU does not pull.

What it can't see, the same as on the MK3S: gears that have ground such a hole that they do not move the filament even backwards, and a filament that gets stuck later, during printing.

**0 with the MMU off**, plain printing from one spool:

- Loading by hand: the gears turn slowly and grab the filament by themselves, nobody would open them otherwise.
- End of the spool: the sensor sees it when there is nothing left to hold, 36 cm of filament stay in the tube. The new filament pushes them out through the
  nozzle, slowly, it takes 2 minutes. The original firmware would shoot the new one into the full tube at 80 mm/s.

## Plan B: a ball or a lever in front of the gears

It says only that the filament is close to the gears, the check of the load does not work then. `Sensor-Gears` = the measured distance, 5 to 20 mm: switch the motors off, push the
filament in by hand until `Sensor Info` changes, mark it at the edge of the extruder, push on until it stops at the gears. The difference is your number. A sensor **behind** the gears is
not supported. Parts drawn by other people, I know them only from the search results:

- [Prusa MINI/+ Extruder Filament Sensor](https://www.printables.com/model/1294791-prusa-mini-extruder-filament-sensor)
- [Prusa Mini rear extruder part with filament sensor](https://printables.com/model/154526-prusa-mini-rear-extruder-part-with-filament-sensor/files)
- [Internal Filament Sensor (IFS)](https://stlfinder.com/model/prusa-mini-internal-filament-sensor-ifs-kFkO3jwc/6363695). **The author warns that the outer two wires have to be
  swapped or the sensor dies.** Believe the table above, not the plug.
