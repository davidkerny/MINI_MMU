# Changelog

Version = Prusa version + build number + our number: `9.2.0+17496.MMU3.<n>`. The printer shows it on the home screen and in `Info`.
The number in work is in [`firmware/VERSION`](firmware/VERSION), it goes up right after a release.
The file and its SHA-256 are in `firmware/release/`, the sources are the patches in `firmware/patches/` of the same commit.

## 9.2.0+17496.MMU3.2g1 (alpha), the GUI version, branch `gui`, 2027-01-02

MINI_MMU 3.2 with the looks of the Bůža MK2.7, [what and why](docs/GUI_VERSION.md). The MMU code is the same, everything of `MMU3.2` below is in it.
**Runs in the simulator, nobody has seen it on a real printer yet.**
[Release](https://github.com/davidkerny/MINI_MMU/releases/tag/fw-9.2.0-MMU3.2g1-alpha) · [file](firmware/release/) · [tests](docs/GUI_VERSION.md#tested)

- **Font Bůža Sans**, proportional: more text on a line, 18 KB of flash back. The letters of the Bůža MK2.7 R7, the lighter small period and colon included.
- Faster start and faster opening of a file, nothing painted twice.
- **16x16 pictures of the G-codes in the file list**, read in the background.
- Home tiles with the glyphs of the Bůža MK2.7, dialogs with an orange title and a line. `Tune` on the printing screen keeps the big tile of MINI_MMU.
- Message history no longer writes behind its buffer, a bug of the original firmware too.
- Texts of the MMU errors in the normal letters where they fit, the longest ones in the small letters.
- Found by the visual check and fixed: letters left on the scale of Live Adjust Z, the second text of the firmware help under its QR code.

## 9.2.0+17496.MMU3.2, in development, no `.bbf` yet

- **[New icons](docs/img/tile_icons.png)** of the home and printing screens: dark grey tiles, the chosen one orange. Only pictures, the program is as big as without them.
  The stock build without the MMU keeps the original ones. Option `TILE_ICONS`, patch 0033.
- **Errors say what to do.** No QR codes, no "we are working on it": what happened, what to check, what to press. A crash shows what crashed and where.
- `MMU FW UPDATE NEEDED` says which firmware the MMU wants and how to flash it, in two short sentences.
- **`MMU NOT RESPONDING` is really shown.** The original firmware throws it away and waits at 0 % forever. Plug the cable back and the print goes on by itself.
- `DISABLE MMU` pressed during a print asks for a filament to be loaded by hand and the print goes on. The original firmware waits for the dead MMU forever.
- Buttons of the MMU errors have whole labels (`DISABLE MMU`, not `DISAB`).
- **Electrical errors of the MMU get their right names**: 24 V dropped, 5 V too low, too hot, short circuit. The original firmware calls most of them `TMC DRIVER ERROR`.
- Unload works also with the filament still in the nozzle, e.g. a new print over a loaded filament, or after a restart of the printer.
- The MMU never pulls a filament which the extruder still holds: after an aborted print, with a cold nozzle, after `RETRY`.
- A command sent to a busy MMU waits for its turn, errors of the running one are shown. The original firmware repeats it in a loop.
- The MMU gets the command after the extruder lets go of the filament, not during the last move. No more race with its 4 s limit.
- **The filament sensor belongs to the extruder gears** (`Sensor-Gears` = 0), as on the MK3S and MK4 with an MMU. The first `MMU Unit > On` asks where it is, `NO` = the original
  place on the tube (165 mm). A printer without an MMU behaves as before, one updated from `MMU3.1` with the MMU on keeps the 165 mm.
- **No empty layers after a bad load**: with the sensor at the gears every new filament goes almost to the nozzle and back to the gears. Stuck on the way or ground by the gears -> it comes
  out, the printer unloads and loads again, the third time with the tip cut off (`Cutter`). 9 s per toolchange.
- The display says `Unloading` and `Loading` also while the extruder moves the filament. It used to stand at 62 % and `Disengaging idler`.
- **Slicer profile:** a toolchange counts for 38 s, not 27. The remaining time was too optimistic. Import the bundle again.
- **The same sensor with the MMU off**: the gears turn during a manual load and grab the filament. After the end of the spool the new filament pushes the
  rest out of the tube at 3 mm/s, not at 80. When nobody comes, the gears stop after a minute and a half and the nozzle may cool down.
- `Filament Sensor Calibration` works with the sensor at the gears: they turn and pull the filament in.
- `FSENSOR FIL. STUCK` says also what to do when there is no filament: adjust the sensor. It used to send you hunting for a ghost.
- **Printed part for the sensor at the gears**: one part, screws from the original sensor, set by one of them. Drawn, not printed yet: [docs/FILAMENT_SENSOR.md](docs/FILAMENT_SENSOR.md)
- **The adapter board Převaděč spojitosti**, revision G14: drawn, files for JLCPCB. Connector for the MK4 cable the very same as on the xBuddy, M4 screws for the forks of the
  MK3 cable, only one cable to the printer, protection against a jack with plus and minus swapped, filters against the noise of the motors. Makes 5.6 V, so an older MMU without the power board runs on it too.
  Lights for every voltage and for the data of the printer and of the MMU, they blink when somebody talks, colours of the MK3 cable next to its pins. An empty place for one output.
  The MMU goes on and off together with the printer, or always, set by a drop of solder. It switches on slowly, so the supply does not feel it. Nobody has built it yet: [hardware/](hardware/), [what can go wrong](docs/FAILURE_MODES.md)
- The extruder starts at once when the filament arrives. It used to stand for 0.2 s while the MMU was already pushing.
- A plain MINI file printed with the MMU on, right after the power-on: the filament stopped 75 mm in front of the nozzle, the print would start with nothing.
- **First layer calibration with the MMU.** The type of the filament chosen in the menu got lost, the printer had no temperature to print with and stood there.
  The original firmware does the same.
- The same calibration offers `LOAD` first when nothing is loaded. It used to be `UNLOAD`, which did nothing and asked again. With a filament of the MMU
  loaded, `UNLOAD` stood at `Parking 0%` until somebody pressed `STOP`. Now it goes back to the MMU and another one comes. The original firmware does both.
- `Load To Nozzle` pushes 14 mm out of the nozzle, 3 mm were too little to judge the colour.
- After such a print the filament goes back to the MMU by itself. The printer used to ask for a temperature and wait.
- With the MMU on, a print sent from Prusa Connect with swapped slots is refused and Connect gets the reason. It used to print from the original slots.
- With the MMU on, the printer warns before the print when the file wants another material than the slot has. It used to say nothing. A slot with no material set stays quiet.
- MMU settings are greyed out while the MMU is off, they used to disappear silently.
- `Device Hash In QR` left the menu, there is no QR code for it any more.
- Built with the compiler Prusa uses, ARM GNU 13.3.rel1, it saves 12 KB of flash. 13 KB are left, Czech included. `build.sh` left the development items on and nothing fitted, fixed.
- **Czech is back**, menus and MMU errors included: English + Czech, the same pair as in the official file. Letters like `ř` in file names too, `MMU3.1` showed `?`.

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
- **Do not flash this one.** A print started over a filament that is still loaded does not unload it properly and ends with MMU errors.
- Before the first print the printer complains about an unknown filament type until you load filament through the menu.
