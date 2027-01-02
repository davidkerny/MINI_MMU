# GUI version: MINI_MMU with the looks of the Bůža MK2.7

**TL;DR:** the same MINI_MMU 3.2, the same MMU code, plus the font, the speed-ups and the file pictures of the
[Bůža MK2.7](https://github.com/davidkerny/Buza_MK2.7) firmware, redrawn for the MINI display standing upright.
Branch `gui`, version `9.2.0+17496.MMU3.2g1`, released as an **alpha**: [the release](https://github.com/davidkerny/MINI_MMU/releases/tag/fw-9.2.0-MMU3.2g1-alpha),
[the file](../firmware/release/), [the slicer profile](../slicer/). `main` stays as it is, so the MMU can be tried without any of this.
**Simulator only, never on a real printer.** Every screen it can show, menu by menu, with the hidden ones and
every error: [SCREENS.md](SCREENS.md).

<img src="img/gui_version.png" width="720" alt="Home screen, the file list with its pictures, an MMU load and an MMU error of the GUI version">

## What is new

| # | What | What you see | Flash |
|---|---|---|---|
| 1 | **Font Bůža Sans**, proportional | more text on a line, fewer cut words: 56 texts of errors overflow in some language, 99 with the old font. Two sizes instead of three | **−18.3 KB** |
| 2 | Faster start | the network without a cable and a computer on the USB do not hold the start. The memory with the settings is read without a pause before every read | ~0 |
| 3 | Faster opening of a file | FatFs looks for a name where it found it last, the pictures in a G-code are skipped, not read letter by letter | +0.3 KB |
| 4 | Nothing is painted twice | a screen goes over the wire once, not twice: less flicker | ~0 |
| 5 | Message history fixed | Prusa's bug: clearing it wrote 7 bytes behind its buffer | 0 |
| 6 | `new (nothrow)` returns null | a failed allocation ends with null, not with the red screen | ~0 |
| 7 | 16x16 pictures in the file list | the picture the slicer saves in the G-code, a placeholder while it is read or when there is none. Read in the background only while the list is open, never during a print | +2.1 KB |
| 8 | Home tiles | the 48x48 glyphs of the home screen style "Icons" of the Bůža MK2.7 R5, on one rounded tile. The printing screen keeps the big tiles of MINI_MMU, `Tune` included | 0, the pictures are in the other chip |
| 9 | Footer | the same items in the same places as on MINI_MMU, only the letters are Bůža Sans | ~0 |
| 10 | Dialogs with a title | orange title and a grey line under it, as on the Bůža MK2.7. The icon went, it stuck to the letters | ~0 |
| 11 | Texts of the MMU errors | the normal 18 px letters where the whole text fits, 85 of the 90 in English and Czech; the longest keep the 13 px ones | ~0 |

All together **887 008 B of 916 480**, 28.8 KiB free. MINI_MMU 3.2 has 903 136 B.

The pictures in the list need a `16x16/QOI` thumbnail in the G-code, [our slicer profile](../slicer/) saves one.

## What the MMU gets

Nothing new. The MMU code is the one of `main`, byte for byte. One thing had to move: the title of an MMU error has 236 px
instead of 220 (228 px, the left edge stays), the capitals of Bůža Sans are wider: `UNEXPECTED MMU ERROR` needs 227 px. The text of an MMU error
is in the normal 18 px letters when it fits in its 144 px, otherwise in the small 13 px ones: the font has no middle size.
The MMU question on the first start gets the new dialog look.

## Not taken

Everything built for a display lying on its side (the whole landscape GUI, tiles with the picture of the last file),
drying of the filament, the G-code editor, copying of files, the MK2.7 machine settings. Menus on a held knob (file: rename,
delete; filament: move, hide) may come later, if the flash and the tests allow.

## Tested

All in the simulator (MINI404 + the real MMU firmware 3.0.4), side by side with MINI_MMU 3.2. The last round on 2027-01-02
ran on the released file `MINI_MMU3_9.2.0+17496.MMU3.2g1.bbf` itself, patches 0034 to 0047.

| Test | GUI version | MINI_MMU 3.2 |
|---|---|---|
| Whole suite, 29 scenarios: prints with the MMU on and off, runouts, toolchanges, cable out, noise, every MMU error in English and Czech, network, power cut, calibrations | **28 passed** | 28 passed |
| `calibration loaded` | fails | fails, in the same place: an old trouble of the test |
| `load` in the full run | failed once: the test looked a minute late, the menu closes itself after 30 s of the simulated time. Fixed in the test, passed since | passed |
| Texts of the MMU errors, en + cs, measured in pixels of Bůža Sans (`check_texts.py`) | 536, all fit, 85 of the 90 MMU texts in the normal letters | 536, all fit |
| Error texts in 9 languages overflowing their box (Prusa's unit test, fails on purpose) | 56 | 99 |
| All unit tests, Prusa's and ours | 1211 of 1214 passed. 3 programs do not build (web server, MMU over Modbus, OpenPrintTag): the GUI patches do not touch them. Those with the letters again after the letters of R7: all passed | not run this time |
| The released file, `bbf_tool.py info` | real Wi-Fi images, bootloader and its digest, printer MINI. The program is the tested build byte for byte, apart from the build id and the date | |
| The letters against the released `.bbf` of the Bůža MK2.7 R7 | both sizes, the pictures and the tables, byte for byte | |

A second agent reviewed all patches. Nothing critical in the MMU code or in printing, its important findings are fixed.
Real printer: **zero hours**.

## Visual check

2027-01-02, simulator. A robot went through every menu of [SCREENS.md](SCREENS.md) with the MMU on and off, each scrolled
to its end, the Tune menu during a print, the first start, then the pictures of all test scenarios and of all MMU errors in
English and Czech: about 380 pictures of each version, side by side.

| Found in the GUI version | Where | Now |
|---|---|---|
| Letters of the menu before stay on the scale | Control or Tune > Live Adjust Z | the scale says it draws only lines, the screen clears its place (patch 0035) |
| The second text runs under the QR code | Info > Firmware Update | it starts under the QR code (patch 0034) |
| Small letters, half of the screen empty | every MMU error | the normal letters where the text fits (patch 0047) |

<img src="img/gui_visual_check.png" width="360" alt="Top: letters left on the Live Adjust Z scale and the text under the QR code of the firmware help. Bottom: the same screens now">

The same in both versions, from Prusa, left as it is: a long value cuts its label (*Preload To MMU* shows `Filament`
without the slot number, *Prusa Connect* `Ho` for Hostname). Rows that cannot be chosen have the same grey in both, with the
thicker letters they look lighter. Menus on a held knob (Experimental, Move Z) have no picture: the simulator knows only a short push.
The GUI version shows whole labels where MINI_MMU cuts them (`Temperature & Fans`, `Left Side [um]`, the MMU menu) and its
message history has no `?` in `215/215 °C`.

## Speed

2027-01-02, simulated time of MINI404: one instruction is 8 ns, the display is as fast as the simulator makes it. Median of
5 rounds, the MMU on, 21 G-codes on the stick, one of them 1.1 MB with the four pictures of [our slicer profile](../slicer/).
gdb notes the time of every draw of the GUI loop and of every move of the knob. *First draw* = from the knob to the end of the
first draw after it, *quiet* = until nothing is drawn for 0.4 s.

| What | MINI_MMU 3.2 | GUI version |
|---|---|---|
| Power on to the first screen | 7.85 s | **4.74 s** |
| Open Settings, Control or Filament, first draw | 126 to 127 ms | 128 to 129 ms |
| One step in a menu, first draw | 4 ms | 5 ms |
| Back on the home screen, first draw | 148 ms | 150 ms |
| ... quiet | 2.7 s, 58 draws: the header scrolls | **0.15 s**, 2 draws |
| Open the file list, first draw | 121 ms, no pictures | 127 ms; the very first time 138 ms and the 16x16 pictures are in at 319 ms, then they come from the cache |
| Open a G-code, first draw / quiet | 111 / 553 ms | 110 / **427 ms** |
| Print with 3 toolchanges, first `T0` to the last unload | 148.37 s | 148.39 s |

The start is 3.1 s shorter. A screen comes just as fast: one draw costs a little more, the letters have four shades and get
blended, but the GUI version does not redraw the header all the time, the name of the firmware fits in it. Printing is the same.
Measured in the simulator only: a real MINI will have other numbers.

## Traps

- The stock MINI build is **not** the same as Prusa's any more: the font changes for everybody. `check_stock_identical.sh`
  holds only on `main`.
- The letters are those of the Bůža MK2.7 R7: both sizes, the pictures of the letters and their table, byte for byte the same as in its released `.bbf`
  (checked 2027-01-02). Their generator lives in that repository, the build does not run it. A new Bůža release can change them: before our release
  dump `font_data::buza_sans_{small,normal}_{bitmap,glyphs}` from our `firmware` with gdb and look for each of the four in its newest `.bbf`.
  A patch of theirs that touches `buza_sans/letters.gen` applies to ours as it is.
- The 16x16 pictures take 6.4 KB of the CCM RAM, 1.3 KB of it are left.
- The simulator cannot hold the knob: a push repeated fast is several clicks, not one long press.
- The simulator reads the display with OCR. It splits words of a proportional font now and then (`success ful`), so its `expect` ignores spaces on this branch.

## Build

The same as `main`: `firmware/build.sh`. The patches 0034 to 0047 are the GUI version.
