# Flash budget of Buddy firmware (MINI focus)

KB below = 1024 B. Numbers: tag v9.1.0, distro GCC 13.2.1 unless said otherwise, measured
Dec 2026 with `scripts/flash_used.py` (identical to the linker's `Memory region FLASH`
line). **The official ARM GNU 13.3.rel1 makes the MINI firmware 12 KB smaller** (C library
built for size), so compare only numbers from the same compiler.

## Contents
1. Regions
2. Method (and traps)
3. Measured numbers
4. Where the MINI flash goes
5. Savings catalogue (MINI)
6. What does NOT help

## 1. Regions

| Printer | MCU | FW flash region (with bootloader) |
|---|---|---|
| MINI (BUDDY board) | STM32F407VGT6, 1 MB | origin 0x08020200, 895 KiB = **916 480 B** |
| MK3.5 / MK4 / Core One (xBuddy) | STM32F427, 2 MB | 1919 KiB = 1 965 056 B (`flash_used.py --region 1965056`) |

RAM on MINI: 130 972 B main + 64 KiB CCMRAM; the stock build uses ~69 % / ~88 %.

## 2. Method

- Cost of a feature = flash of build WITH minus build WITHOUT (same preset, one CMake
  switch). Attribute it with `scripts/sym_diff.py ELF_WITH ELF_WITHOUT 'label=regex' ...`.
  LTO puts everything into ltrans units, so map-file per-object numbers are meaningless.
- `scripts/sym_sizes.py` sums symbols by regex for one ELF. Use `--top` and READ the top
  symbols - regexes on names lie:
  - `snake` = `SelftestSnake` (Calibrations & Tests sequence: fans, XY, Z, heaters,
    filament sensor calibration, first layer) and `G26::print_snake` - not a game.
    (A Snake game existed in MK4 development builds around 4.x; it is gone in 9.x.)
  - `translat` = mostly `TranslatableStringT<...>`, i.e. the English UI strings themselves.
  - `crash` = crash detection (`Crash_s`, user feature) and crash dump.
- Anonymous string literals have no symbol: symbol sums miss ~1-2 KB.
- Always state which configuration a number belongs to. `DEVELOPMENT_ITEMS_ENABLED`
  defaults to YES in CMake and moves MINI by 31 KB (see below).

## 3. Measured numbers

| Build | FLASH used | Note |
|---|---|---|
| MINI default (`DEVELOPMENT_ITEMS_ENABLED=YES`) | 914 868 B (99.82 %) | free 1 612 B |
| MINI `DEVELOPMENT_ITEMS_ENABLED=NO` | **882 692 B (96.31 %)** | free 33 788 B; dev menus, error-test screen, experimental settings, e2ee (+ RSA private/AES-decrypt parts of mbedTLS it pulls in) |
| MINI `CONNECT=NO` | 814 576 B | -100 292 B |
| MINI `LOG_LOWEST_SEVERITY=3` (no info logs) | 906 696 B | -8 172 B |
| MINI `-Os` also at LTO link | 912 832 B | -2 036 B (compile is already `-Os`) |
| MK3.5 default (MMU on) | 1 152 128 B | |
| MK3.5 `HAS_MMU2=NO` (+temporary M1702 guard) | 1 089 572 B | MMU costs **62 556 B** flash, +1 176 B RAM |

v9.2.0, official ARM GNU 13.3.rel1, `DEVELOPMENT_ITEMS_ENABLED=NO`:

| Build | FLASH used | Note |
|---|---|---|
| MINI English | 871 756 B | |
| MINI English + Czech (the official `.bbf`) | 872 436 B | **a language costs 0.7 KB**, its texts are in the external flash |
| the same + MMU3 of MINI_MMU | 920 728 B | does not fit by 4 248 B, the MMU costs 47.2 KB |
| the same, fonts of the two languages only (-9.8 KB), no info logs (-7.5 KB) | 903 152 B | free 13 328 B |
| English + MMU3, the same savings | 896 160 B | the Czech letters are 6.1 KB |

MMU cost split on MK3.5 (symbol deltas): MMU core + GUI + FSM ~37.7 KB (incl. ~7.5 KB
inlined into `marlin_server::_server_print_loop`), tool mapping / spool join /
multi-filament change / print-preview mapping ~17.8 KB, MMU FW update over the printer
(`mmu2_bootloader`) ~2.9 KB, Connect MMU reporting ~1.5 KB, unnamed ~1.2 KB.
Estimated MMU on MINI without tool mapping, spool join and FW update: ~40-47 KB.

## 4. Where the MINI flash goes (default build, symbol groups, approximate)

| Group | KB |
|---|---|
| mbedTLS (Connect TLS; e2ee adds RSA private/AES) | 48.5 |
| Connect client | 44-46 |
| lwIP | 43.9 |
| PrusaLink HTTP server + API (`nhttp`, `link_content`) | 36-41 |
| fonts (3 regular `latin_and_accents` bitmaps = 36.9) | 38.0 |
| selftest + wizard (incl. SelftestSnake) | 31.8 |
| transfers (Connect download / upload) | 23.0 |
| UI strings (`TranslatableStringT`) | 22.7 |
| network GUI | 19.4 |
| footer | 13.7 |
| USB host / MSC | 10.0 |
| crash detection + crash dump | 8.3 |
| metrics / syslog | 6.4 |
| input shaper | 6.3 |
| USB device (CDC) | 5.0 |
| e2ee (dev items only) | 4.6 |
| QR (qrcodegen needed by Connect registration) | 4.6 |
| PrusaLink legacy OctoPrint API | 2.0 |
| ESP flasher | 1.5 |

## 5. Savings catalogue (MINI, keeping Connect + PrusaLink)

| Tier | Item | Saves | User impact |
|---|---|---|---|
| 0 | `DEVELOPMENT_ITEMS_ENABLED=NO` | 31.4 KB (measured) | green dev menus, error-test screen, e2ee; official releases ship without them (proven on 9.2.0, `build-in-container.md` section 2) |
| 1 | `LOG_LOWEST_SEVERITY=3` | 8.0 KB (measured) | none (fewer info log lines) |
| 1 | QR on error screens (keep qrcodegen for Connect registration) | ~1.5 KB | no QR on error screens |
| 2 | Fonts EN+CZ glyphs only (124 instead of 170) | 9.7 KB (computed) | DE/FR/ES/IT/PL accents in file names render as `?` |
| 2 | Metrics / syslog | ~6.4 KB | remote metrics setting gone |
| 2 | Legacy OctoPrint API of PrusaLink | ~2.0 KB | old slicers / plugins using the OctoPrint API |
| 3 | Fonts EN only (96 glyphs) | +6.0 KB | Czech accents too |
| 3 | `-Os` at link (`CMAKE_*_FLAGS_RELEASE`) | 2.0 KB (measured) | whole-FW codegen change, needs regression testing |
| 3 | `LOG_LOWEST_SEVERITY=4` | ~2-4 KB | none |
| 4 | USB device (printing over the USB cable) | ~5 KB | OctoPrint / Pronterface over USB |
| 4 | On-screen Wi-Fi wizard | ~5-7 KB | Wi-Fi only via INI file from USB stick |
| - | `CONNECT=NO` | 98 KB | usually unacceptable to the user |

Fonts: 4 bpp bitmaps, bytes per glyph 11x18 = 99, 9x16 = 72, 7x13 = 46 (217 B per glyph
for the three regular fonts). Charsets are generated by
`src/module/gui/font_data/font.py` (`latin_and_accents` = Latin + all chars of the
cs/de/es/fr/it/pl `.po` files = 170 glyphs; English msgids + `?°` + Latin = 96;
+ Czech = 124). Changing the charset is a code change in that generator + `FONTS` list.

Apply cuts only in the build that needs them (own CMake option), so the stock build
stays byte-identical, and in tier order until the target fits with >= 2 KB margin.

## 6. What does NOT help internal flash

Everything under resources lives in the external SPI flash (xflash) on printers with
`RESOURCES` (MINI included): PrusaLink web UI (`/web/index.html`, `main.*.js`,
`main.*.css`, favicon, gzipped), images (`/qoi.data`), translations (`/lang/*.mo`),
ESP firmware (`/esp/*`), MMU firmware (`/mmu/fw.bin`), puppy firmwares. Shrinking the web
page, images or translations frees nothing in internal flash. See
`src/resources/CMakeLists.txt`.

The other way round too: new icons cost nothing inside, as long as the name and the size in pixels stay. Put them into an
own folder and let `src/resources/QoiGenerator.cmake` take them over the original ones (branch `SIGNATURE_OAK` shows how),
the other builds do not change by a byte.

Dropping a language does not help either: 0.7 KB of code, the letters are dropped separately.

Also already minimal: MINI default preset is English-only (`mini`, the official files are `mini-en-cs` and so on), `TMC_DEBUG`
is off, `bsod()` stores only `__FILE_NAME__` + line, `assert` is compiled out (NDEBUG).
