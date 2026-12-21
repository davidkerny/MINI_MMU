# Testing Buddy firmware and PrusaSlicer MMU profiles

## Contents
1. Unit tests
2. MINI404 simulator
3. Regression rules
4. PrusaSlicer MMU (SEMM) profile keys

## 1. Unit tests

- Presets `unittests_debug` / `unittests_release` (host compiler):
  `cmake --preset unittests_release -B build-tests && ninja -C build-tests && ctest --test-dir build-tests`
  (`utils/build_tests.py` wraps this).
- MMU: `tests/unit/lib/Marlin/MMU2` (`mmu2_protocol_logic_test.cpp`,
  `mmu2-printer_test.cpp`, `mmu2_percentage_test.cpp`).
- Text fitting of translated/English texts into layouts:
  `tests/unit/lang/text_fit` (`mini_display_tests.cpp`, `large_display_tests.cpp`).

## 2. MINI404 simulator (VintagePC fork of QEMU)

- Dependency `mini404` 0.9.10 from bootstrap: `.dependencies/mini404-*/qemu-system-buddy`.
- Wrapper: `python utils/simulator [BUILD_DIR] --printer MINI|MK4|XL`
  `--buddy-extra-opt/-X <one qemu token>` repeated for extra QEMU options; it adds
  machine, kernel, icount, USB CDC console, optional script console, USB stick
  (`fat:rw:` dir), xflash/EEPROM images, port-forward for HTTP.
- Expose a free UART to the host, e.g. MINI USART1 (chardev id `stm32uart0`, numbering
  is zero-based: USART1 = 0) as a pty:
  `-X -chardev -X pty,id=stm32uart0` and attach a protocol emulator to the pty.
- MINI404's built-in MMU bridge exists only for the MK4/Core One machine models; for
  MINI use an MMU3 protocol emulator (115200 8N1, MMU3 request/response frames as in
  `lib/Prusa-Firmware-MMU/src/modules/protocol.*`).
- Verify the exact chardev ids / pty paths against the MINI404 version in use.

## 3. Regression rules (what "nothing may break" means in practice)

- Stock preset of every touched printer still builds; for the printer you modified,
  the build without the new option must be byte-identical (compare `flash_used.py`
  plus a symbol-table diff with `sym_diff.py` = 0).
- Unit tests green; text_fit for any new layout.
- Simulator scenarios: feature disabled -> old behaviour (filament change M600,
  runout via sensor, print from USB, network); feature enabled -> new scenarios.
- Hardware checklist last; measurements before the first power-up of new wiring.

## 4. PrusaSlicer MMU (single-extruder multi-material) profile keys

Bundle: `PrusaSlicer-settings-prusa-fff`, file `PrusaResearch/<version>.ini`
(2.5.18 used here). MINI printers: "Original Prusa MINI & MINI+",
"... Input Shaper" (`printer_model = MINIIS`, start G-code checks `M862.3 P "MINI"`).
MMU3 printer presets exist for MK3S, MK3.5, MK3.9, MK4(S), CORE One - none for MINI.

`[printer:*MK3.5MMU3*]` - useful starting point:

```
single_extruder_multi_material = 1
cooling_tube_retraction = 40
cooling_tube_length = 20
parking_pos_retraction = 85
extra_loading_move = -25
extruder_colour = #FF8000;#DB5182;#3EC0FF;#FF4F4F;#FBEB7D
retract_length_toolchange = 0,0,0,0,0
```

MK3.5 MMU3 start G-code also has `M862.6 P "MMU3"` (FW feature check) and MMU register
writes (`M708 A0x1e X12` = pulley current), end G-code unloads with `M702`.
For a Bowden printer (MINI) re-measure `cooling_tube_*`, `parking_pos_retraction`,
`extra_loading_move` on the actual hotend and use the "@MMU" filament variants
(ramming parameters, cooling moves). Deliver as an importable config bundle (.ini).
