# Filament sensor in the extruder

**TL;DR:** the sensor on the PTFE tube, with which Prusa blessed the MINI, says "there is filament somewhere in a hose". The MMU needs to know
"the gears **hold** the filament and **can move it**". So the sensor has to watch the gears open, like on the MK3S and MK4 with an MMU. Same three wires, the firmware
counts with it.

> State: the firmware is ready for it and tested in the simulator. The printed part has to be picked and tried on a real extruder.

## Why it matters for the MMU

| | Sensor on the tube (stock MINI+) | Sensor in the extruder |
|---|---|---|
| Says that | filament passed a point far in front of the gears | filament is at the gears |
| Blind path before the gears | about 165 mm, the MMU pushes by guess | 0 to 20 mm |
| Filament did not reach the gears | found out when the print is in the air | found out at once, the MMU stops and shouts |
| Filament stuck on the way to the hotend, the gears grind it | nobody knows, **empty layers** | found out before the print goes on, only with A below |
| Filament broken inside the tube after unloading | sensor lies "all clear" or "still there" by luck | says what is in the extruder |
| Tube to the extruder replaced by a longer one | measure and set again | only the length MMU to extruder changes |

## Two ways to build it

| | A: the gears themselves, like the classic MMU chimney | B: ball or lever above the gears |
|---|---|---|
| How | the sensor watches the idler: filament between the gears opens them by a fraction of a millimetre | filament pushes a ball or a lever on its way in |
| Proves | filament **is between the gears and they can move it** | filament is 5 to 20 mm above the gears |
| Difficulty | needs a precise lever, ratio about 1:5, and a way to calibrate it | easy, tolerant |
| `Sensor-Gears` in the menu | **0** | measured distance, 5 to 20 mm |
| State | **the firmware counts with it**, mechanics and calibration are still to be invented | plan B, if A does not want to behave |

For whoever draws the lever of A:

- Without filament the light has to pass, open gears have to block it. **The chimney of the MK3S and MK3.5 does it the other way round**, so a plain copy of
  its lever will say "filament" when there is none.
- Take a filament of 1.65 mm as the thinnest one that still has to switch the sensor, and give the lever a screw to set it.

Somebody already fought this battle. Candidates to print and measure first, before drawing our own:

- [Prusa MINI/+ Extruder Filament Sensor](https://www.printables.com/model/1294791-prusa-mini-extruder-filament-sensor)
- [Prusa Mini rear extruder part with filament sensor](https://printables.com/model/154526-prusa-mini-rear-extruder-part-with-filament-sensor/files): the stock sensor inside the
  rear part of the extruder
- [Internal Filament Sensor (IFS)](https://stlfinder.com/model/prusa-mini-internal-filament-sensor-ifs-kFkO3jwc/6363695): a variant with an IR lever. **The author warns that the
  outer two wires have to be swapped or the sensor dies.** Believe the table below, not the plug.

I know them only from the search results, I have not seen the parts. What to check: PTFE coupling for the MMU tube on top, no gap where a filament tip
can catch, lever returns by itself, works with soft and transparent filament.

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

**Setting the lever:** `Control > Calibrations & Tests > Filament Sensor Calibration`, with the tube taken off the extruder. The gears turn empty first and the sensor has to stay off.
Then they grab the filament you push in and turn there and back, the sensor has to stay on. If they pull the filament in, the display does not change and it comes out again
after 5 cm, the lever does not see it: move the screw.

How to measure number 1: switch the motors off, push the filament in by hand until the sensor in the `Info` menu changes, mark it at the edge of the extruder, push on until it
stops at the gears. The difference is your number.

A sensor **behind** the gears is not supported.
