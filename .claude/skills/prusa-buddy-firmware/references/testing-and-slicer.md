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

- After changing the code **rebuild both variants** before claiming they pass (`ninja Marlin_MMU2_tests Marlin_MMU2_Bowden_tests`),
  a stale binary passes happily.
- The upstream `IOSim` tests only replay answers of the MMU. What the printer **sends** is not compared, those checks are commented out.
  Test the order of extruder moves, commands and sensor states with the model of the MMU in `mmu2_fake_mmu_test.cpp` (MINI_MMU patch 0013).
- Catch2 runs the tests in a random order. Try a few hundred seeds (`--rng-seed`); a mock which leaves its hooks behind crashes only in some of them.
- Prove a new test: compile the old source next to it (`ninja -t commands`, replace the path) and see the test fail.

## 2. MINI404 simulator (VintagePC fork of QEMU)

The working setup with a **real MMU3 firmware compiled for a PC** on the other end of the UART is in MINI_MMU, `firmware/test/` (README there).
`simctl.py` turns the knob, takes screenshots, waits for a text, pulls filament, mutes the cable. Use it instead of writing another one.

- MINI404's own MMU exists only for the MK4 and Core One machines. USART1 of the MINI is the chardev `stm32uart0`.
- 0.9.10 needs patches for the MINI: ADC factory calibration (division by zero), TMC2209 answering too fast, heaters driven by hardware PWM (they went to
  full power on any PWM and never switched off -> MAXTEMP), the serial port asking the DMA twice for one byte (one byte in ~100
  doubled or replaced by 0, the MMU link restarted every second and the screen blamed the wiring).
- Fix that in the UART, not in the DMA: the ADC needs every single request. One lost sample shifts all channels, the bed then reads the nozzle -> `MAXTEMP`.
- Print stops, screen says `PRINTING`, no error: the step timer (TIM14) lost its compare event, the original simulator never matches again. Real chip: again in 65 ms.
  Proof: write a new `CCR1` from inside the firmware (`call memcpy` in gdb, plain `set` does not reach peripherals) and the print goes on.
- **Speeds, positions, races: only with `-icount`** (`EXACT=1` in MINI_MMU). Normally the CPU and the main loop of QEMU share one lock and step interrupts come late:
  the extruder does 4 to 17 mm/s instead of 20 and the filament ends centimetres away. `-icount shift=3,align=off` counts time by instructions, every step is on time,
  half of the real speed, other work on the computer does no harm. Whatever is connected has to follow the same clock: our patch writes it to the file from `MINI404_CLOCK`.
  Bonus: with gdb holding the printer the MMU stops too.
- In `-icount` everything runs in one thread, so `current_cpu` does not tell an access of the CPU from one of the DMA any more.
- Network: `-netdev user,id=mini-eth,hostfwd=tcp:127.0.0.1:8080-:80 -global stm32f4xx-ethernet.connected=true`. The computer is 10.0.2.2 for the printer.
  PrusaLink then works in a browser, `firmware/test/net/fake_connect.py` plays Prusa Connect (websocket `/p/ws`, message = type, 8 hex digits of the command ID, body).
- All error screens at once: `errors.py` makes the MMU report each code, takes a picture and checks that there is a button. After any change of an error dialog run it again.
- Error screen that makes no sense? Break on `ProtocolLogic::SuppressShortDropOuts`, print `r0` (reason) and the DMA buffer. Then fix the layer that lies.
- Give the USB stick as a real FAT32 image. The virtual one (`fat:rw:dir`) fails to read the ends of some files, the printer then complains about a file that is fine.
- Without `-icount` more than two simulators at once on 4 cores -> false `motor driver communication error`.
- `twist -1` = next item, `twist 1` = previous one. A screenshot during a redraw is black, take another one.
- Debugging: start with `-gdb tcp::PORT`, then `gdb-multiarch` with **the same ELF the simulator runs**. A new build during the run makes the symbols lie.
  A printer that hangs: `bt` of the marlin task shows it in seconds. A crash: pull `dump.bin` out of the xflash image and read the registers of the task.
- Crash on purpose (`scenarios.sh crash`): stop the marlin task in `manage_inactivity()`, set `$pc` to a word `0xde00` in the CCM RAM, or to `_bsod()` with `r0`-`r2` = text, file, line.
  The knob does not leave the crash screen, `$pc` = `sys_reset()` does. Wrong temperature: `thermistor::Set(330)`; a low one matters only with the heater on.
- The password of PrusaLink (user `maker`) is the `api_key` which the printer sends to Connect in its first `INFO`.
- Settings live in RAM as one struct: `ptype /o config_store_ns::CurrentStore` gives the offsets, a unique value finds the base. That way a test can switch
  an option on or mark a selftest as passed (the simulated bed heats too slowly for the real one).
- An item equal to its default is not stored at all -> a new default changes the setting of everybody who has never touched it. When that hurts, make the default
  mean "not set" and decide at the place where it is read.
- Test the unhappy paths: cable out (also in the middle of a command), noise on the line, empty slot, filament left loaded, every button of every error screen,
  the MMU disabled during a print. That is where all the serious bugs were.

## 3. Regression rules (what "nothing may break" means in practice)

- Stock preset of every touched printer still builds; for the printer you modified,
  the build without the new option must be byte-identical (compare `flash_used.py`
  plus a symbol-table diff with `sym_diff.py` = 0).
- `HAS_BOWDEN()` is on for the stock MINI as well, guard MMU changes with `HAS_MMU2() && HAS_BOWDEN()`. An innocent new local variable is enough to change
  the stock binary, keep the original lines in `#else`.
- The proof takes half an hour once, then a minute: keep the build tree, `git am` only the new patches on top and compare again.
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

PrusaSlicer 2.9 and newer: the place of the purge tower belongs to the project (3MF file
`Metadata/Prusa_Slicer_wipe_tower_information.xml`), `wipe_tower_x`/`wipe_tower_y` in a profile are ignored. A new project
starts at 180, 140 mm, that is off a 180 mm bed; `A` (Arrange) puts it back. Named presets can be sliced without a window:
`--datadir D --printer-profile P --print-profile Q --material-profile "F1;F2;..."`, presets as files in `D/printer`, `D/print`,
`D/filament`, plus a `D/PrusaSlicer.ini`.
