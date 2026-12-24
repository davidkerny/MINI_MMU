# MINI_MMU

**Five filaments on a Prusa MINI+.** MINI owners have been begging for an MMU for years and never got one.
Well, šmytec, its time has come.

An MMU3 hangs off the one connector on the Buddy board that
nobody ever used, and with the MMU switched off the printer prints single-material as before.

<img src="docs/img/screens.png" width="492" alt="Home screen and Filament MMU menu on the Prusa MINI">

> **Alpha, do not flash it yet.** Works in a [simulator](firmware/test/), never been on a real printer. The published `MMU3.1` has [known bugs](CHANGELOG.md), `MMU3.2` with the fixes is in the works.

| Piece | State |
|---|---|
| [Firmware 9.2.0 + MMU3](firmware/release/) | released `MMU3.1`, in development `MMU3.2`, 13 KB of flash to spare |
| [Převaděč spojitosti](hardware/), the adapter board | routed, files for JLCPCB ready, five bare boards for 2 $. Nobody has built it yet |
| [PrusaSlicer profile](slicer/) | done, 5 print profiles, PLA and PETG |
| [Wiring guide](docs/WIRING.md) | done |
| [Filament sensor at the extruder gears](docs/FILAMENT_SENSOR.md) | firmware ready, one printed part drawn, set by a screw. Nobody has printed it yet |
| [Buddy board I/O bible](docs/BUDDY_IO_BIBLE.md) | done, every pin of the board |

**What was really tested:** [test report](docs/TEST_REPORT.md). **What changed:** [changelog](CHANGELOG.md).
**Where it goes next:** [handoff](HANDOFF.md). **Who decided what:** [meetings](MEETINGS.md).

## Try it

1. Build the wiring: [docs/WIRING.md](docs/WIRING.md). Did the text on the back of the board send you or your AI here? This is the page you want.
2. The firmware is unsigned, so the Buddy board needs its appendix broken off, [here is how](https://help.prusa3d.com/article/flashing-custom-firmware-mini-mini_14). **There is no way back.** Prusa says the warranty survives it, but whatever a printer without an appendix breaks or burns is your problem.
3. Copy the `.bbf` from [firmware/release/](firmware/release/) to a USB stick, plug it in, restart the printer.
4. `Settings > MMU Unit > On`, it asks where the filament sensor is. Then `Settings > Hardware > MMU` for the distances.
5. `Filament > Preload To MMU`: pick a material for every slot, the MMU pulls the filament in.
6. Load the [slicer bundle](slicer/).

Unofficial community project, not affiliated with Prusa Research. Your printer, your fingers, your risk.
