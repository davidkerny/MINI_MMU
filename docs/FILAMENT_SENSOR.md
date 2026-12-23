# Filament sensor in the extruder

**TL;DR:** the sensor on the PTFE tube, with which Prusa blessed the MINI, says "there is filament somewhere in a hose". The MMU needs to know
"the gears **hold** the filament and **can move it**". Two small printed parts and one new screw move the same sensor to the gears, like on the MK3S and MK4
with an MMU. It is set by a screw.

> State: drawn, checked against the CAD of the original extruder (nothing collides, the light gets covered) and Prusa's photos of it, sliced. **Not printed yet, never been on a real extruder.**
> The firmware is ready for it and tested in the simulator.

<img src="img/sensor.png" width="600" alt="Sensor on the left side of the extruder: flag on the tension screw, bracket with the IR board and the calibration screw">

A filament opens the gears, the idler pulls its tension screw 3 mm into the extruder. The flag rides on that screw and covers the light of the IR board. The bracket holds
the board on a leaf spring and the calibration screw moves it. The original parts stay as they are, nothing gets drilled or printed again.

## What you need

| Part | Where to get it |
|---|---|
| [flag.stl](../hardware/extruder-sensor/flag.stl) | print from **black** PETG, infrared light goes through the pretty colours |
| [bracket.stl](../hardware/extruder-sensor/bracket.stl) | print from PETG, 4 perimeters |
| **Screw M3x50** | buy, the only new one |
| IR board, its cable, screw M2x8 | the original sensor on the tube |
| Screw M3x40 | the original tension screw of the idler |
| Screw M3x25 | the lower one of the two that hold the extruder on the printer |

Both parts print the way they lie in the file, no supports, 6 g in total. Source: [extruder-sensor.scad](../hardware/extruder-sensor/extruder-sensor.scad), after a change of it run
[check.py](../hardware/extruder-sensor/check.py), it looks for collisions with the original extruder.

## Putting it together

Filament out, printer off.

1. Take the extruder off the printer: two screws M3x25 from the front, top left (it holds the inspection door as well) and bottom left. The motor stays on it.
   Leave the top right one alone, that is the axis of the idler.
2. The tube from the MMU goes 28 mm deep into the extruder, in place of the original one. The screw M3x12 on the back of the extruder clamps it.
3. Take out the tension screw with its spring.
4. Screw the IR board to the bracket with the M2x8: connector up, light gate in the window of the frame.
5. Put the extruder back. The upper screw is the original one, with the inspection door on it, tightened only so much that the door still opens.
   The lower one is the M3x40 and holds the bracket as well.
6. M3x25 into the side of the bracket. This is the calibration screw, it cuts its own thread.
7. Screw M3x50, on it the flag, then the spring, back into the hole of the tension screw. The blade of the flag goes into the groove of the bracket.
   Tighten it until there are **6 mm between the flag and the extruder**, without filament. That is the
   [original tension](https://help.prusa3d.com/article/idler-screw-tension_177367), head flush with the plastic.
8. Cable to J9 as before. It is 40 cm long: try it with the extruder all the way up.

## Setting it

1. `Info > Sensor Info`, no filament in the extruder.
2. Turn the calibration screw **counterclockwise until the display changes from `NINS` to `INS`**.
3. Turn it **back by one and a half turns**. One turn moves the sensor by 1 mm.
4. Check: `Control > Calibrations & Tests > Filament Sensor Calibration`. The gears turn empty first and the sensor has to stay off. Then they grab the filament you push in,
   through the tube or without it, and turn there and back, the sensor has to stay on. If they pull it in, the display does not change and the filament comes out again
   after 5 cm, the sensor does not see it: another half a turn counterclockwise.

Tension of the idler first, the sensor second: one turn of the tension screw moves the flag by 0.5 mm.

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
| 2 | signal, PB4 | open collector with a 10k pull-up to 5 V in the sensor |
| 3 | GND | GND |

| Signal | The printer reads |
|---|---|
| pulled to GND, light passes | no filament |
| about 5 V, light blocked | **filament** |
| nothing connected | sensor not connected, the firmware finds out by itself |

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
