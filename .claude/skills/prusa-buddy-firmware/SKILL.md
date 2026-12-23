---
name: prusa-buddy-firmware
description: Know-how and tools for Prusa Buddy firmware (github.com/prusa3d/Prusa-Firmware-Buddy), the firmware of Prusa MINI/MINI+, MK3.5, MK3.9, MK4, Core One and XL. Covers building it in a restricted or cloud container (blocked toolchain download, distro GCC shims, ESP SDK stub), presets and HAS_* feature options, measuring and cutting internal flash (the MINI is 96-100 % full), the repo's coding and commit rules, Buddy (MINI) board hardware including the free J23 expansion connector pinout, MMU2/MMU3 integration (UART, reset, PD board power, grounding, porting the MMU to the MINI), MINI404 simulator testing and PrusaSlicer MMU profiles. Use it whenever the user mentions Prusa firmware, the Buddy or xBuddy board, modding a Prusa MINI, an MMU on a Prusa printer, the flash size of printer firmware, or wants to build, modify, test or flash Prusa printer firmware, even if they do not name the repository.
---

# Prusa Buddy firmware

Practical knowledge from putting an MMU3 on the Prusa MINI (github.com/davidkerny/MINI_MMU, firmware 9.1.0 and 9.2.0, Dec 2026).
Facts tied to a version say so; re-check them with grep when the user is on a different tag.

## Ground rules

1. **Nothing that already works may break.** Put every change behind a feature option
   (`HAS_X()` / CMake), keep new features off by default, and prove that the build
   without the option is byte-identical (`scripts/flash_used.py` + `scripts/sym_diff.py`
   showing 0 B). Users run these printers for real prints; a silent regression costs
   them a failed print or a bricked board.
2. **Follow the repo's own rules** - `doc/contributing.md` and `.claude/CLAUDE.md` in the
   repo: main branch `private`, rebase merges, condition code on capabilities not
   printer models, end `#if/#elif` chains over printers with `#else #error`, compile a
   missing feature out completely (config store items and menu items too), exclude its
   files in CMake, `/// @file` first line and `#pragma once`, snake_case, no author
   headers, English imperative commit subjects with a lowercase module prefix
   (`mmu: Add USART1 transport for BUDDY`).
   Formatter: clang-format **16** (`pip install clang-format==16.0.6`), version 18 gives other
   results. It re-indents a whole table because of one `#if` inside; put `// clang-format off` around such a table.
3. **Measure, do not guess, and say which configuration a number belongs to.**
   `DEVELOPMENT_ITEMS_ENABLED` defaults to YES and alone moves the MINI by 31 KB.
   Read the top symbols behind any regex-based estimate (see the "snake" trap in
   `references/flash-budget.md`).
4. **Blocked hosts:** ask the user to allow them (typical: developer.arm.com,
   help.prusa3d.com, forum.prusa3d.com; GitHub release assets / archives of unattached
   repos). Do not route around a block through mirrors on your own.
5. **Clean up after measurements:** remove the ESP SDK stub, revert temporary source
   edits, and tell the user which build directories must never be flashed.
6. **Plan first when asked to plan.** If the user says it is the preparation stage, do
   not implement until they explicitly give the go.

## Quick start: build and measure

```bash
git clone --depth 1 --branch v9.1.0 https://github.com/prusa3d/Prusa-Firmware-Buddy buddy
cd buddy && python3 utils/bootstrap.py            # may stop at the gcc download
export PATH=$PWD/.dependencies/cmake-3.28.3/bin:$PWD/.dependencies/ninja-1.10.2:$PATH
cmake --preset mini_release_boot -B ../build-mini \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/cmake/AnyGccArmNoneEabi.cmake \
  -DCUSTOM_COMPILE_OPTIONS="-D__int64_t_defined=1" \
  -DCMAKE_EXE_LINKER_FLAGS="-Wl,--defsym=libsysbase_syscalls_init=_Z24libsysbase_syscalls_initv"
cd ../build-mini && ninja -j$(nproc) firmware     # 3-5 min: run in the background
python3 <skill>/scripts/flash_used.py firmware
```

The two shims are only needed with the distro toolchain (`gcc-arm-none-eabi` from apt).
Everything else - presets, switches, known errors, the ESP SDK stub - is in
`references/build-in-container.md`.

## Source map

| What | Where |
|---|---|
| Feature options per printer | `ProjectOptions.cmake` (`set_feature_for_printers`, `define_boolean_option`) |
| Presets | `CMakePresets.json` (`<printer>_<debug\|release>_<boot\|noboot>`) |
| Pin tables per board | `src/common/hwio_pindef.h` |
| UART instances / DMA | `src/device/stm32f4/peripherals_uart.cpp`, `hal_msp.cpp` |
| Display-size layouts | `include/guiconfig/GuiDefaults.hpp` (`HAS_MINI_DISPLAY` = 240x320) |
| Marlin config per printer | `include/marlin/Configuration_<PRINTER>*.h` |
| MMU | `src/mmu2/`, `lib/Marlin/Marlin/src/feature/prusa/MMU2/`, `lib/Prusa-Firmware-MMU/` |
| xflash resources (web UI, images, .mo, ESP/MMU FW) | `src/resources/CMakeLists.txt` |
| Font charsets | `src/module/gui/font_data/font.py` |
| Log level | `src/logging/include/logging/log.hpp` (`LOG_LOWEST_SEVERITY`) |
| Dependencies, build driver, simulator | `utils/bootstrap.py`, `utils/build.py`, `utils/simulator` |
| Unit tests | `tests/unit/...` (presets `unittests_*`) |

## MINI hardware in one breath

STM32F407VGT6; USART2 = TMC, USART6 = ESP, **USART1 free on J23**. J23 (Molex MicroClasp 55932-1010, **one row**, 2.0 mm, pin 1 next to USB-A):
1 PE0, 2 PB5, 3 PB6 TX, 4 PB7 RX, 5/6 PB8/PB9 = config-EEPROM I2C (never use), 7/8 +3.3 V via ferrite, 9/10 GND.
The published schematic is rev 1.0.0 only, real boards carry higher numbers: measure pins 1 to 4 (MCU legs 97, 91, 92, 93) before wiring.
Details: `references/mini-hardware.md`, everything else about the board: `docs/BUDDY_IO_BIBLE.md` in MINI_MMU.

## References - read when the task needs them

| File | Read when |
|---|---|
| `references/build-in-container.md` | building, toolchain problems, CMake switches, build errors |
| `references/flash-budget.md` | anything about flash size: numbers, method, savings catalogue, what does not help |
| `references/mini-hardware.md` | Buddy/MINI pinouts, connectors, power, MMU board (MM-control) pinout |
| `references/mmu-integration.md` | MMU code structure, porting the MMU to another board, how the MINI port works, MMU behaviour nobody documents |
| `references/testing-and-slicer.md` | unit tests, running MINI404 with an MMU, debugging it with gdb, regression rules, PrusaSlicer MMU profile keys |

## Scripts

| Script | Use |
|---|---|
| `scripts/flash_used.py ELF... [--region B]` | flash used/free exactly as the linker reports; deltas between ELFs |
| `scripts/sym_sizes.py ELF 'label=regex'... [--top N]` | size of symbol groups in one ELF |
| `scripts/sym_diff.py ELF_WITH ELF_WITHOUT ['label=regex'...]` | what a feature costs, symbol by symbol |
| `scripts/kicad_net_to_json.py BOARD.net OUT.json` | KiCad 5 netlist to JSON |
| `scripts/conn_pins.py OUT.json --mcu U10 --map stm32f407_lqfp100 J23` | connector pinout traced to MCU pins (also `--map atmega32u4_tqfp44` for the MMU board, MCU `U4`) |
| `scripts/esp_stub.sh create\|remove REPO` | temporary ESP SDK stand-in for measurement builds only |
