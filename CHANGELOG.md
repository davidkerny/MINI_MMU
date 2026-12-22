# Changelog

Version = Prusa version + build number + our number: `9.2.0+17496.MMU3.<n>`. The printer shows it on the home screen and in `Info`.
The file and its SHA-256 are in `firmware/release/`, the sources are the patches in `firmware/patches/` of the same commit.

## 9.2.0+17496.MMU3.1 (alpha), 2026-12-22

First build. **Runs in the simulator, nobody has seen it on a real printer yet.**
[Test report](docs/TEST_REPORT.md) · [file](firmware/release/)

**Firmware**
- MMU3 on the MINI: UART on J23 (USART1), reset on PE0. Off after the installation, the MINI is then a plain MINI.
- Toolchange for a printer with a Bowden tube, hidden from the slicer: positions stay the same as on the MK3.5.
- `Settings > Hardware > MMU`: Front PTFE Length, Sensor-Gears, Gears-Nozzle, **Idler StallGuard**, Selector StallGuard, Restart and Home.
- MMU errors as text with buttons, no QR code.
- Filament sensor anywhere from the extruder (0 mm) to 220 mm in front of it.
- Left out: spool join, tool mapping, MMU firmware update from the printer (use PrusaSlicer), the languages (English only).
- Flash: 904 212 of 916 480 B, 12 268 B free for more tuning items.

**Slicer:** bundle `slicer/MINI_MMU3.ini`, 5 print profiles, PLA and PETG.

**Hardware:** adapter schematic revision A, FULL and LITE build, BOM with LCSC numbers. Not routed, not built.

**Docs:** I/O bible of the Buddy board, wiring, filament sensor in the extruder.

**Known problems**
- **Do not flash this one.** It can crash with `INTERNAL ERROR` when a print starts while a filament is still loaded in the extruder.
- The last filament is not unloaded at the end of a print when its type is not known.
- A long plain-text G-code shows `Not sliced for Input Shaping` although it is. Only a warning, `PRINT` goes on. Under investigation, maybe the simulator.
- Before the first print the printer complains about an unknown filament type until you load filament through the menu.
