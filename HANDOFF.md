# HANDOFF

_Rewritten at every stop. Last: 2026-12-22 morning, release `MMU3.1` (alpha)._

## State

| Piece | State |
|---|---|
| Upstream | `v9.2.0` (official build `9.2.0+17496`) |
| Firmware port | works in the simulator, `firmware/patches/` on top of `v9.2.0`, still work-in-progress commits |
| Release | `firmware/release/MINI_MMU3_9.2.0+17496.MMU3.1.bbf`, git tag `fw-9.2.0-MMU3.1` |
| Tests | [docs/TEST_REPORT.md](docs/TEST_REPORT.md) |
| Adapter board | schematic rev A with a FULL and a LITE build, netlist checked by script, no independent review yet |
| Docs, slicer profile | done |

## Numbers that matter

- MINI firmware region 916 480 B, `MMU3.1` takes 904 212 B: **12 268 B free**. Rule: never under 2 KB.
- Official 9.2.0 with English and Czech: 872 436 B.
- LEDs would cost about 3 KB (measured on the MK3.5 code).

## Next steps, in this order

1. **Open bug:** a long plain-text G-code (190 KB) shows `Not sliced for Input Shaping`. The second part of `GCodeInfo::load` ends early on the target, the same code on a PC
   reads the file correctly. We did not touch that code. Find out whether it is the simulated USB or an upstream bug: repeat it with the stock firmware.
2. Print the sliced 3-colour file to the end in the simulator.
3. Test with the sensor at 0 mm.
4. Independent review of the firmware and of the schematic.
5. Split the work-in-progress patches into clean commits, run `firmware/build.sh` and `check_stock_identical.sh` from a clean checkout. **Neither script has been run as a whole yet.**
6. Write down where the flash was saved.
7. Real hardware. First thing to watch: the MMU and the extruder pulling against each other (test report).

## Traps

- `DEVELOPMENT_ITEMS_ENABLED` defaults to YES in CMake and costs 31 KB. Official builds do not have it.
- "Snake" in the source is the calibration sequence, not a game.
- J23 is one row of 10 pins, 2.0 mm. Pins 5 and 6 are the EEPROM of the printer, hands off.
- Simulator: a pinned thermistor must follow the target, otherwise the printer rightly stops. Use one nozzle temperature in the test files.
