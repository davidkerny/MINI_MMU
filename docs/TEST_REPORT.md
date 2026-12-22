# Test report: 9.2.0+17496.MMU3.1

**TL;DR:** toolchanges, errors, tuning menu and plain single-material printing work in the simulator. Real hardware: **zero hours**.

## How

| Part | What was used |
|---|---|
| Printer | [MINI404](https://github.com/vintagepc/MINI404) 0.9.10 with three of our fixes (`firmware/test/mini404/`), it runs the real `.bbf` |
| MMU | the **original MMU3 firmware 3.0.4** compiled for a PC, with simulated motors, FINDA, filament and tubes (`firmware/test/mmu_emulator/`) |
| Between them | the UART at real speed, 115200 Bd |

Heating was faked: we set the simulated thermistor by hand to 215 °C, because the simulated heater overshoots into `MAXTEMP`.

The simulator checks the logic, not the physics. Skipped steps, tips, stringing, heating and electricity will show on the table.

## Results

| # | Test | Result |
|---|---|---|
| 1 | Unit tests of the MMU code, stock and Bowden variant | 34 + 34 passed |
| 2 | Stock MINI build from our sources against the original 9.2.0 | the same size; the only differences are 27 shifted source line numbers in error reports and the build date. Measured before the last small menu change |
| 3 | Print with the MMU **off** (file from USB, homing, bed probing, lines) | finished, 100 % |
| 4 | Print with toolchanges T0 → T1 → T4, sensor on the tube (165 mm) | finished, no error |
| 5 | The same with the sensor in the extruder (10 mm) set in the menu | all three loads and both unloads without an error |
| 6 | Unload at the end of the print | slot 5 back in the MMU, after choosing the filament type by hand (the test file does not contain it) |
| 7 | Empty slot during T1 | screen `FINDA DIDNT TRIGGER` with `RETRY`; filament added, `RETRY` pressed, print finished |
| 8 | Idler StallGuard changed in the menu 7 → 9 | written to the MMU (`W19 9`), read back as 9 after both sides were restarted |
| 9 | Sliced files (PLA, PETG, 3 colours, 22 toolchanges) | sliced by PrusaSlicer 2.7.2, the bundle loads and the G-code checks pass |
| 10 | Full print of the sliced file in the simulator | **not finished yet** |
| 11 | Thermal protections | tripped twice by our clumsy simulated heater, both times rightly |

**How hard do the MMU and the extruder pull against each other?** While both hold the filament, their positions differed by -4.1 to 11.5 mm at the moment the idler
let go. Nothing failed in the simulator, but a simulated filament does not grind. **Watch this first on the real thing.**

## Not tested

Real MMU, real printer, adapter board, Wi-Fi, Ethernet, PrusaLink and Connect with this build, print longer than a few minutes, power loss during a toolchange.
