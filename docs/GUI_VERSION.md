# GUI version: MINI_MMU with the looks of the Bůža MK2.7

**TL;DR:** the same MINI_MMU 3.2, the same MMU code, plus the font, the speed-ups and the file pictures of the
[Bůža MK2.7](https://github.com/davidkerny/Buza_MK2.7) firmware, redrawn for the MINI display standing upright.
Branch `gui`, version `9.2.0+17496.MMU3.2g1`. `main` stays as it is, so the MMU can be tried without any of this.
**Simulator only, never on a real printer.** Every screen it can show, menu by menu, with the hidden ones and
every error: [SCREENS.md](SCREENS.md).

<img src="img/gui_version.png" width="720" alt="Home screen, file list, MMU menu and MMU error of the GUI version">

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
| 8 | Home tiles | the 48x48 glyphs of the home screen style "Icons" of the Bůža MK2.7 R5, on one rounded tile | 0, the pictures are in the other chip |
| 9 | Footer | the same items in the same places as on MINI_MMU, only the letters are Bůža Sans | ~0 |
| 10 | Dialogs with a title | orange title and a grey line under it, as on the Bůža MK2.7. The icon went, it stuck to the letters | ~0 |

All together **886 944 B of 916 480**, 29.5 KB free. MINI_MMU 3.2 has 903 136 B.

The pictures in the list need a `16x16/QOI` thumbnail in the G-code, [our slicer profile](../slicer/) saves one.

## What the MMU gets

Nothing new. The MMU code is the one of `main`, byte for byte. One thing had to move: the title of an MMU error has 236 px
instead of 220 (228 px, the left edge stays), the capitals of Bůža Sans are wider: `UNEXPECTED MMU ERROR` needs 227 px. The text of an MMU error
is smaller: 13 px lines instead of 16, the font has no middle size. The MMU question on the first start gets the new dialog look.

## Not taken

Everything built for a display lying on its side (the whole landscape GUI, tiles with the picture of the last file),
drying of the filament, the G-code editor, copying of files, the MK2.7 machine settings. Menus on a held knob (file: rename,
delete; filament: move, hide) may come later, if the flash and the tests allow.

## Tested

All in the simulator (MINI404 + the real MMU firmware 3.0.4), side by side with MINI_MMU 3.2, on 2027-01-01.

| Test | GUI version | MINI_MMU 3.2 |
|---|---|---|
| Whole suite, 29 scenarios: prints with the MMU on and off, runouts, toolchanges, cable out, noise, every MMU error in English and Czech, network, power cut, calibrations | **28 passed** | 28 passed |
| `calibration loaded` | fails | fails, in the same place: an old trouble of the test |
| Texts of the MMU errors, en + cs, measured in pixels of Bůža Sans (`check_texts.py`) | 536, all fit | 536, all fit |
| Error texts in 9 languages overflowing their box (Prusa's unit test, fails on purpose) | 56 | 99 |
| Unit tests of the text layout, the glyph store and the windows | passed | passed |

A second agent reviewed all patches. Nothing critical in the MMU code or in printing, its important findings are fixed.
Real printer: **zero hours**.

## Traps

- The stock MINI build is **not** the same as Prusa's any more: the font changes for everybody. `check_stock_identical.sh`
  holds only on `main`.
- The letters are those of the Bůža MK2.7 R5 BETA 1, byte for byte the same as in its released `.bbf`. Their generator lives in that repository, the build does not run it.
- The 16x16 pictures take 6.4 KB of the CCM RAM, 1.3 KB of it are left.
- The simulator reads the display with OCR. It splits words of a proportional font now and then (`success ful`), so its `expect` ignores spaces on this branch.

## Build

The same as `main`: `firmware/build.sh`. The patches 0034 to 0046 are the GUI version.
