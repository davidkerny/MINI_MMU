# HANDOFF

_Rewritten at every stop. Last: 2026-12-22, `MMU3.2` in development, `MMU3.1` (alpha) released. No new `.bbf` until the list below is done._

## State

| Piece | State |
|---|---|
| Upstream | `v9.2.0` (official build `9.2.0+17496`) |
| Firmware port | works in the simulator, `firmware/patches/` = clean commits on top of `v9.2.0` |
| Tests | [docs/TEST_REPORT.md](docs/TEST_REPORT.md), how to run the simulator: [firmware/test/](firmware/test/README.md) |
| Adapter board | schematic rev A reviewed, FULL and LITE build, not routed |
| Docs, slicer profile | done |

## Numbers that matter

[docs/FLASH.md](docs/FLASH.md). LEDs would cost about 3 KB (measured on the MK3.5 code).

## Next steps, in this order

1. Real hardware. First thing to watch: the MMU and the extruder pulling against each other (test report).
2. The sensor at the gears: how to build it and make it adjustable (Q3 in [MEETINGS.md](MEETINGS.md)).
3. Only then more tuning items for the menu, 9 KB of flash wait for them.

## Traps

- `DEVELOPMENT_ITEMS_ENABLED` defaults to YES in CMake and costs 31 KB. Official builds do not have it.
- "Snake" in the source is the calibration sequence, not a game.
- J23 is one row of 10 pins, 2.0 mm. Pins 5 and 6 are the EEPROM of the printer, hands off.
- Before a test check that no old simulator is left: `pgrep -fa qemu`. It holds the port and the USB image.
- Simulator: always with `EXACT=1`, then several can run at once. Without it one at a time: on a busy computer it loses the USB stick
  (`USB drive or file error`) and invents pulling between the MMU and the extruder.
