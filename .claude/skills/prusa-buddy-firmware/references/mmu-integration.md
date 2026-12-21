# MMU2/MMU3 support in Buddy firmware (and porting it to the MINI)

Code facts are from tag v9.1.0. Re-check with grep before relying on line-level details.

## Contents
1. How MMU support is switched on
2. Where the code lives
3. Things hard-wired to xBuddy / large display
4. MINI port plan (prepared, not implemented yet)
5. Wiring summary for MINI

## 1. Feature options (`ProjectOptions.cmake`)

- `set_feature_for_printers(HAS_MMU2 "MK4" "MK3.5" "COREONE" "COREONEL")`.
  Override per build with `-DHAS_MMU2=YES/NO`.
- `HAS_MMU2_OVER_UART`: YES only for `BOARD=XBUDDY` without puppies (MK4, MK3.5 use
  UART6). Core One talks to the MMU through the xBuddy extension puppy
  (`xbuddy_extension.set_mmu_power()` / `set_mmu_nreset()`). Other boards: NO.
- `if(HAS_TOOLCHANGER OR HAS_MMU2)` turns on `HAS_TOOL_MAPPING` and `HAS_SPOOL_JOIN`;
  their GUI (`screen_tool_mapping`, print-preview mapping) is 480x320 only.
- The MMU firmware hex (`firmware-mmu` 3.0.4 dependency) becomes the xflash resource
  `/mmu/fw.bin`; `src/mmu2/mmu2_bootloader*` flashes it into the MMU over the UART.
- `error_codes_mmu` is linked for every printer ("TODO once MMU is not necessary").

## 2. Where the code lives

| Path | Content |
|---|---|
| `lib/Marlin/Marlin/src/feature/prusa/MMU2/` | MMU logic (`mmu2_mk4.cpp`), `protocol_logic`, `mmu2_config.h` (per-printer lengths; non-loadcell printers hit `#error "Beware - this part has been tuned for MK35"`) |
| `lib/Prusa-Firmware-MMU/` | MMU firmware sources; `src/modules/protocol.*` shared protocol, `src/config/config.h` motor currents |
| `src/mmu2/` | Buddy glue: power, serial, bootloader (FW update), fsensor, fsm, progress/report converters, error converter, maintenance, fail bucket |
| `src/buddy/mmu_port.cpp` | xBuddy MMU power: 24 V soft start (pulse charging or ADC watchdog), reset around power-up |
| `src/hw/xbuddy/hw_configuration.cpp` | reset polarity and push-pull/open-drain by xBuddy BOM (`has_inverted_mmu_reset`: BOM >= 37) |
| `src/common/hwio_pindef.h` | `ext_reset` (PG8), `ext_pwr_enable` (PG2) on xBuddy |
| `src/device/stm32f4/peripherals_uart.cpp` | `UART_MMU` (xBuddy: USART6), `uart_init_mmu()` 115200 8N1, `BufferedSerial uart_for_mmu` with 32 B DMA RX buffer |
| `src/device/stm32f4/hal_msp.cpp` | UART MSP / DMA setup per board |
| `src/gui/screen/screen_filament_change.cpp` | MMU error dialog `FrameMMUNotice` (title, text, QR, hand icon, 3 buttons) |
| `src/gui/screen_menu_filament_mmu.cpp`, `MItem_mmu.*`, `menu_items_hw_mmu.cpp` | MMU menus |
| `src/marlin_stubs/M70X*`, `pause/*` | load/unload/filament change incl. MMU paths |

Reset sequence (`src/mmu2/mmu2_power.cpp`, over-UART variant): activate ext reset,
5 ms, deactivate, 5 ms. Power-on: activate reset, switch 24 V (soft start), release reset.

## 3. Hard-wired assumptions to fix when porting

- `src/mmu2/mmu2_serial.cpp` `check_recovery()` reads `USART6->CR3 & USART_CR3_DMAR`
  and `MMU_RX_GPIO_Port/MMU_RX_Pin` directly - generalize to the board's UART.
- `src/mmu2/mmu2_power.cpp` includes `hw_configuration.hpp` (xBuddy only); the BUDDY
  board (MINI) has none.
- `include/guiconfig/GuiDefaults.hpp`: `MMUNoticeTitleRect/TextRect` are `Rect16(0,0,0,0)`
  "Not used on MINI"; the notice QR/icon rects in `screen_filament_change.cpp` are
  absolute 480x320 coordinates (QR at x = 350). A 240x320 layout must be made
  (text + buttons). `tests/unit/lang/text_fit/mini_display_tests.cpp` can check fitting.
- `mmu2_config.h` has no block for a Bowden printer without loadcell.
- Cold pull (`M1702.cpp`): `unload_ptfe()` / `load_ptfe()` are unguarded while the
  phases exist only with toolchanger/MMU; irrelevant for MINI (no `HAS_COLDPULL`).
- `mmu2_mk4.cpp` uses `spool_join` unconditionally - guard it with `HAS_SPOOL_JOIN()`
  when spool join is turned off.

## 4. MINI port plan (status: prepared, waiting for the user's go)

Goal: MINI + MMU3, single-material behaviour unchanged, nothing that works may break.

- New build: preset `mini_release_boot` + `-DHAS_MMU2=YES` (+ chosen flash cuts in own
  options). The stock MINI build must stay byte-identical (compare symbol tables / size).
- `HAS_MMU2_OVER_UART` for BUDDY: `UART_MMU = USART1` (PB6/PB7), MSP + DMA2 Stream2 Ch4
  already exist.
- `ext_reset` = PE0 push-pull, idle HIGH; no power switch (MMU has its own 24 V):
  `power_on()` = reset pulse, `power_off()` = stop talking.
- No tool mapping / spool join / MMU FW update on MINI (saves ~20 KB); flash MMU FW
  3.0.4 via the MMU's USB + PrusaSlicer.
- MMU disabled by default in the config store -> unchanged single-material behaviour.
- `mmu2_config.h` MINI block; start values from `include/marlin/Configuration_MINI_adv.h`
  (FILAMENT_CHANGE_FAST_LOAD 320, SLOW_LOAD 40, UNLOAD 400 mm), tune on hardware.
- MINI+ filament sensor (PB4) acts as the printer-side sensor for the MMU.
- Flash: see `flash-budget.md` (MMU ~40-47 KB; with dev items off MINI has ~33 KB free).
- Deliverables: .bbf, wiring doc (Czech, TL;DR), PrusaSlicer bundle "MINI+ MMU3".

## 5. Wiring summary for MINI

```
J23.7 +3V3 --------------------> shifter LV
J23.3 TX  --[1k]---------------> LV1 <-> HV1 --> MMU P1.2 RX
J23.4 RX  <-[1k]---------------- LV2 <-> HV2 <-- MMU P1.3 TX
J23.1 PE0 --[1k]---------------> LV3 <-> HV3 --> MMU P1.5 RESET (AC-coupled, needs 5 V edge)
                                  HV  <-------- MMU P5.2 +5 V (PD board)
J23.9 GND ---------------------> GND ---------- MMU P5.6 GND   (only with a separate PSU)
24 V PSU (+) --[2 A slow fuse]--> MMU +24 V (P2.1/2 or PD board input)
24 V PSU (-) -------------------> MMU GND (P2.3/4)
```

- MMU3 with the PD board makes its own 5 V; never feed 5 V or 24 V into J23.
- Separate 24 V PSU recommended (no change to the MINI power path); tapping the MINI
  150 W PSU works power-wise but needs a splice in the PSU cable (no free 24 V + GND on
  the board) and then the signal cable carries no GND.
- Ground loop: only if both PSUs tie DC- to protective earth; harmless for 115200 Bd
  UART because MMU motor current returns to its own PSU.
