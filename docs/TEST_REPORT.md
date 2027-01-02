# Test report: 9.2.0+17496.MMU3.2, in development

**TL;DR:** toolchanges, unloading, error screens, tuning menu and plain single-material printing work in the simulator. Real hardware: **zero hours**.
The GUI version `MMU3.2g1` (alpha, branch `gui`) has its own table: [GUI_VERSION.md](GUI_VERSION.md#tested), the whole suite ran on its released file.

## How

| Part | What was used |
|---|---|
| Printer | [MINI404](https://github.com/vintagepc/MINI404) 0.9.10 with our fixes (`firmware/test/mini404/`), it runs the real `.bbf` |
| MMU | the **original MMU3 firmware 3.0.4** compiled for a PC, with simulated motors, FINDA, filament and tubes (`firmware/test/mmu_emulator/`) |
| Between them | the UART at real speed, 115200 Bd |
| Compiler | the one Prusa uses, ARM GNU 13.3.rel1. The original 9.2.0 built with it gives the same program as in the file from Prusa, 872 436 B. Only the icons are packed in another order |

The simulator checks the logic, not the physics. Skipped steps, tips, stringing and electricity will show on the table.

## Results

| # | Test | Result |
|---|---|---|
| 1 | Unit tests of the MMU code, stock and Bowden variant | 37 + 40 passed, also in 325 random orders |
| 1b | Unit tests of Prusa Connect in the MINI + MMU configuration | 53 passed, the tests of the other printers as well |
| 2 | Stock MINI build from our sources against the original 9.2.0 | **identical**, except for 38 shifted source line numbers in error reports, the date and the hash of the commit |
| 3 | Print with the MMU **off** (file from USB, homing, bed probing, lines) | finished, 100 % |
| 3b | A plain MINI file, MMU **on**, right after the power-on | T0 loaded up to the nozzle, printed, unloaded back to the MMU, no question asked |
| 3c | One-colour model sliced with our MMU profile, slot 3 | loaded once, finished, 100 %, everything back in the MMU |
| 3d | First layer calibration, MMU **on**, nothing loaded | loads slot 1, prints the pattern, finished. The heater test before it was skipped, the simulated bed heats too slowly |
| 3d2 | The same with a filament of the MMU loaded, `UNLOAD` pressed | back to the MMU, another type chosen, loaded, the pattern printed. It used to stand at `Parking 0%` until somebody pressed `STOP` |
| 3e | `MMU Unit` switched on for the first time | asks for the place of the sensor, `YES` = 0, `NO` = 165 mm. Switched off and on again, it does not ask any more. Already on before the update: 165 mm stays |
| 4 | Print with toolchanges T0 → T1 → T4, sensor at the gears (0 mm) | finished, no error, every load proved by a trip through the tube and back |
| 5 | The same with the sensor on the tube (165 mm) and in the extruder (10 mm) | finished, no error. Nothing gets proved here, the sensor can't see it |
| 5b | Sensor at the gears, the filament got **stuck in the middle of the tube**, the gears were grinding it | found out, unloaded and loaded three times, then `LOAD TO EXTR. FAILED` with what to do. Tube freed, `CONTINUE` pressed, the print went on |
| 5c | The same, the gears missed the filament | found out at once, unloaded and loaded again, no error screen |
| 5d | The same, the gears did not let go of the filament | the MMU did not pull, the printer tried again by itself and went on |
| 5e | The spool ran out in the middle of a print, sensor at 165 and 0 mm | stopped at once, the rest of the filament went out, a new one loaded, colour confirmed, the print went on from the same spot |
| 5e2 | `Filament Change` in the `Tune` menu during a print | unloaded, ejected, new filament asked for and loaded, colour confirmed, the print went on |
| 5e3 | Cutter on, the gears missed the filament | the MMU cut the tip, the second attempt went through |
| 5f | MMU **off**, sensor at the gears (0 mm): manual load, print, the spool ran out, new filament | the gears grab the filament, the 36 cm left in the tube go out at 3 mm/s, the print goes on |
| 5f2 | The same, nobody comes with a new filament | the gears turn for a minute and a half, then the question comes back and the nozzle cools down. Filament inserted, heated again, the print goes on. `Load Filament` left alone in the menu stops by itself too |
| 5g | The same with the sensor at its original place, also with the old filament stuck in the nozzle | the same screens as in the original firmware |
| 6 | Unload at the end of the print (`M702 W2`, file without filament type) | OK, also `M702` alone. Broken in `MMU3.1` |
| 7 | Empty slot during T1 | screen `FINDA DIDNT TRIGGER` with `RETRY`; filament added, `RETRY` pressed, the toolchanges went on to the last one |
| 7b | All 44 errors of the MMU, one after another, English and Czech | each has a text that fits the display and a button. Found on the way: the original firmware calls every trouble with a motor driver `TMC DRIVER ERROR` and has no text for low 5 V, fixed |
| 7b2 | The printer switched to Czech | menus, the question about the sensor, tuning items and loading are Czech. A file called `Držák žárovky, šňůra.gcode` shows with all its letters |
| 7c | The whole `Filament MMU` menu: preload, load, load again, unload, eject, cut, and `Loading Test` | each does what it says |
| 8 | Idler StallGuard changed in the menu 7 → 9 | written to the MMU (`W19 9`), read back as 9 after both sides were restarted |
| 9 | Sliced files (PLA, PETG, 3 colours, 22 toolchanges) | sliced by PrusaSlicer 2.9.4 and 2.7.2, the bundle loads and the G-code checks pass |
| 9b | One toolchange from pulling out the old filament to the new one at the hotend | 38 s, the same with the sensor at the gears (with the check) and on the tube (without it) |
| 10 | The sliced PLA file printed from the first to the last line, 40 minutes, 3 colours, sensor at the gears | **finished, 100 %**, 21 unloads and 22 loads, every load proved, not a single MMU error, everything back in the MMU at the end |
| 10a | The same file with the sensor on the tube (165 mm) | **finished, 100 %**, not a single MMU error, everything back in the MMU |
| 10a2 | A small `.bgcode` straight from PrusaSlicer 2.9.4, PLA and PETG, 7 loads, the nozzle between 170 and 230 °C, sensor at 0 and 165 mm | **finished, 100 %**, not a single MMU error |
| 10a3 | A file for PETG, the slot is set to PLA | `Wrong filament type` before the print, `ABORT` or `PRINT`. Slot corrected, or with no material set: not a word |
| 10b | Printer restarted with a filament loaded, new print, `Unload filament now?` answered `YES` and `NO` | unloads from the nozzle, loads again, prints |
| 10c | Print stopped from Prusa Connect in the middle of a load | everything goes back into the MMU by itself. The printer asks only when it does not know the material |
| 10d | Pause during a toolchange | the toolchange gets finished first, then it pauses. Resumed, went on |
| 10e | Power cut during a load, the filament in the tube and later on the sensor | the next print offers to unload it, loads again without an error |
| 11 | Thermal protections | tripped by a wrong temperature every time they should |
| 12 | MMU cable pulled out during a toolchange | screen `MMU NOT RESPONDING`; plugged back, the print goes on by itself |
| 12b | An MMU with firmware 3.0.3, and one that answers like the old 1.0.6 of the MMU2S | screen `MMU FW UPDATE NEEDED`, nothing moves |
| 12c | MMU without power when the printer starts | the tile `Filament` stays grey, the first toolchange says `MMU NOT RESPONDING`. Power comes later: it connects by itself |
| 13 | The same as 12, `DISABLE MMU` pressed, sensor at 165 and 0 mm, before and after the extruder let go of the old filament | the printer asks for a filament to be loaded by hand and the print goes on |
| 13b | Filament sensor switched off in the settings | the MMU goes off with it. It can't be switched on without the sensor, the screen says why |
| 13c | `Filament Sensor Calibration`, sensor at the gears, on the tube and with the MMU off | passed. A lever that does not see the filament: it comes out again after 5 cm |
| 13d | Sensor broken or badly set, it sees a filament all the time | the print stops at the first load with `FSENSOR FIL. STUCK`, nothing gets printed. Sensor mended, `RETRY` pressed, the print goes on |
| 13e | Printed part of the sensor in the CAD of the original extruder, on a PC ([check.py](../hardware/extruder-sensor/check.py)) | nothing collides. Calibrated as the guide says, it sees the filament after 1.3 to 1.5 mm of the 2.6 to 3.7 mm the tension screw makes, also with the head 0.8 mm off flush. **Not printed** |
| 14 | Every 7th byte on the cable broken | screen `COMMUNICATION ERROR`; cable mended, `RESTART` pressed, the print goes on |
| 15 | Crashes and red screens, provoked on purpose, English and Czech | each says what has happened and what to do |
| 16 | 25× homing in a row, MMU off | finished |
| 17 | Toolchange aborted, stuck, cold nozzle, lost messages, printer restarted with a filament inside | passed, unit tests against a model of the MMU |
| 18 | **PrusaLink** over Ethernet | page, login, status, upload, download, delete work |
| 19 | **Prusa Connect** (our stand-in for the server) | the MINI reports an MMU3 with 5 slots; start, stop, pause, resume and `RETRY` on an MMU error work from there. A print with swapped slots is refused and it says why |
| 20 | Memory after all that, MMU + Connect + PrusaLink | at least 2.4 KB of the stack of the print task and 17 KB of the heap never used, in all the runs above |
| 21 | The [new icons](img/tile_icons.png): home screen with the MMU on and off, print running, paused, stopped, finished, and a print from a computer over USB | all 14 show, the plain one and the chosen one |

**Do the MMU and the extruder pull against each other?** Measured with the exact clock of the simulator (`EXACT=1`), over 40 toolchanges, sensor at 0 and 165 mm:

- while both hold the filament, they differ by **1.1 mm at most** at the moment the idler lets go
- every toolchange ends with the tip **74 to 77 mm from the nozzle**, the slicer expects 75

A simulated filament does not grind, does not bend and the tube has no play. **Watch this first on the real thing.**

## Not tested

Real MMU, real printer, printed sensor, adapter board, Wi-Fi, the real server of Prusa Connect.
