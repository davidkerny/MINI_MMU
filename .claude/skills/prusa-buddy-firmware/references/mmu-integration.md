# MMU2/MMU3 support in Buddy firmware (and porting it to the MINI)

Code facts are from tags v9.1.0 and v9.2.0. Re-check with grep before relying on line-level details.

## Contents
1. How MMU support is switched on
2. Where the code lives
3. Things hard-wired to xBuddy / large display
4. The MINI port (done) and undocumented behaviour of the MMU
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
- One noisy sample stops the reception: the ST HAL aborts the DMA at any NE, FE or ORE flag, `check_recovery()` opens it again after the line was quiet for 50 ms. The heartbeat and
  `DropOutFilter` cover it, but a clean RX wire is worth more.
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

## 4. The MINI port (done, simulator only so far)

Patches: `firmware/patches/` in github.com/davidkerny/MINI_MMU. Build with `-DHAS_MMU2=YES`; costs 47 KB (9.2.0, official compiler), 17 KB of it saved elsewhere (`flash-budget.md`).

**Bowden toolchange.** MMU printers expect the filament sensor behind the extruder gears and a short way to the nozzle. The MINI has it the other way round.
- Load: the MMU pushes `sensor-to-gears + 20 mm` past the sensor (register Extra_Load_Distance, 8 bits), then the extruder feeds the tube.
  The tip ends 75 mm from the nozzle, exactly where an MK3.5 leaves it, so the slicer profile does not know about the tube.
- Unload: always retract the whole way **from the nozzle** plus 30 mm. Nothing tells whether the filament has been parked by the G-code.
- The MMU starts pulling only when the sensor turns off (4 s timeout), but here only the MMU can pull the filament out of the sensor. The printer reports
  "off" as soon as the extruder has let go, and the truth again if the MMU pulls in vain (its pulley position is register 0x1A).

- **The sensor has to watch the gears open** (distance 0, like the MK3S chimney): no lie needed, the sensor turns off when the gears let go, and it is the only way to
  prove a load. `TryLoad()`: push the filament to 35 mm from the nozzle and pull it the same length back. What the gears have slipped on the way forward is missing on the way
  back, the filament comes out of them and the sensor turns off. Same principle on the MK3S and MK3.5, printers with a loadcell watch the E stall instead.
  It has to go through the whole tube: a stroke right behind the gears passes, the filament gets stuck later, the gears grind it and the printer prints air.
- A sensor on the tube proves nothing. With the distance 0 set by mistake it says "filament" all the time and every check passes in vain -> the distance has no
  silent default: "not set" until the MMU gets switched on for the first time, then ask.
- The same sensor with the MMU off: standing gears never open, so nobody can load by hand. `extruder_fs_independent = false` (upstream "MMU rework" of the MK4)
  makes them turn during a manual load. After the spool runs out the rest of the filament stays in the tube, push it out slowly.
- The same for the sensor selftest (`M1981`, `selftest_fsensors.cpp`): it needs `SELFTEST_FSENSOR_EXTRUDER_ASSIST()`, upstream has it for the Nextruder only. Stop the gears once the
  sensor sees the filament, the upstream loop throws it out after 50 mm of turning, counted also before it was inserted.
- The MINI reads **light = filament, blocked light = no filament**, the MK3S and MK3.5 the other way round. Mind it when borrowing their mechanics.

- **Never tell the MMU "released" unless the extruder has really turned.** The planner silently drops moves when the hotend is cold (`tooColdToExtrude`) and
  when the print is being aborted (`planner.draining()`). After an abort forget the active slot, the tip is somewhere in the tube.
- `extruder` (the active slot) is lost by a restart of the printer, the MMU remembers its own in the EEPROM. Sensor on + no known slot = unload first.
- Same with `T`: finish the retraction first, then send it. Sending it during the last move saves a second and loses the race once in a while (`0x8004`).
- After `RETRY` the MMU waits just 4 s for the sensor to turn off, unloading a Bowden tube takes longer -> unload before sending the button.

**Things about the MMU that nobody documents**
- With the MMU on, only FINDA watches for a runout. A flickering extruder sensor does not stop the print.
- A single move after `planner_abort_queued_moves()` starts 200 ms late (`BLOCK_DELAY_FOR_1ST_MOVE`), the MMU pushes in the meantime. `planner.start_moving()` skips the wait.
- A busy MMU rejects commands (`U0 R`). Ask `Q0` what it is doing, do not repeat the command in a loop.
- Spool empty (FINDA) in the middle of a print: `gcode_interrupt("M600 A P ...")` stops at once and replays the rest of the move later. Blocked during a toolchange.
- **A file without `T` (plain MINI file) with the MMU on**: the print server adds `M109, T0, G92 E0, G1 E50, G1 E62` in front of it. After the power-on the MINI thinks
  it is at X180.4, `prepare_move_to()` silently ignores every G1 outside of 0 to 180, extrusion included -> nothing gets to the nozzle. `mapi::extruder_move()` is not affected.
- `M701` with an MMU takes the type from the slot (`UpdateCurrentFilamentType()`) and throws away the one the user has just chosen. First layer calibration then
  has no temperature. Upstream bug, store the type before the load.
- `M702 W2` asks for a temperature when the type is unknown and waits. `M702` alone does not, `FilamentType::for_current_tool_heuristic()` knows the type from the G-code comments.
- The cutter works only before the last attempt to load, not in every toolchange.
- `mapi::extruder_move()` ignores the flow (`M221`), `G1 E` does not. The MINI and MK3 start G-codes set `M221 S95`.
- MMU error with one action has its button in the middle of three (`NoOperation, X, NoOperation`), dialogs that count buttons from the left lose it.
- Upstream bugs in the texts: every MMU error has the bit 0x8000 set and `ContainsBit()` compared it too -> all motor driver errors look like `TMC DRIVER ERROR`;
  0x800D (low 5 V) has no text at all.
- Without `HAS_TOOL_MAPPING` Prusa Connect may still send a print with swapped slots, upstream ignores the swap silently -> refuse such a command.
- Without `HAS_TOOL_MAPPING` nobody compares the materials of the slots with the file either, the tools mapping screen does that. `PrintPreview::stateFromPrinterCheck`
  throws `VirtualToolCheck::filament_type` away; keep it for the MMU and the ordinary list of incompatibilities shows it, texts included.
- The check of `M862.6 P"MMU3"` runs when the print is being started. In the first seconds after the power-on the MMU is not connected yet -> `Sliced for MMU`.
- `marlin_server::enqueue_gcode()` ends with a red screen when the queue is full. From inside of a running G-code use `inject()`.
- MMU3 firmware has to be exactly the version the printer expects (3.0.4).
- Only registers 0x17 to 0x19 (StallGuard thresholds) and 0x22 (Bowden length) survive a restart of the MMU. Set the others from the G-code by `M708`.
- Upstream drops `MMU_NOT_RESPONDING`: with a silent MMU the printer waits at 0 % forever. The same after `DISABLE MMU` on an error screen.
  `manage_response()` never returns when the state is `Stopped`.
- After `Reset` the state goes through `Bootloader` for about 10 s before the MMU gets connected.
- Printing with the MMU on a W240H320 display: no tool mapping, no spool join, error screens need their own layout (24 characters x 9 lines).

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
- **The MMU3 cables have no 5 V wire** (8 wires, both the MK3S+ and the MK4 one), pin 5 of the xBuddy connector ends in nothing. The 5 V side of a level shifter takes 2 mA for
  two 4k7 pull-ups: 24 V - 4k7 - LED - 5.1 V Zener is enough, no converter. Only an older MMU without the PD board wants 5 V (about 0.15 A) from outside, better 5.6 V: its input
  fuse and diode take 0.6 V.
- Separate 24 V PSU recommended (no change to the MINI power path). Tapping the MINI 150 W PSU works too: +24 V by a Y cable at the faston J5 of the Buddy board (no fuse there,
  add 2 A slow), GND under one of its M3 screws.
- Ground loop: only if both PSUs tie DC- to protective earth; harmless for 115200 Bd
  UART because MMU motor current returns to its own PSU.
- **MMU connector of the xBuddy (J6)** = Molex CLIK-Mate 503154-1290 (LCSC C563952), standing, SMD, 2x6, 1.5 mm. The lying 503148-1290 takes the same cable: plug 503149-1200, crimps 502579-0000.
  Pins, seen from the printer: 1 TX, 3 RX, 5 +5 V, 6 RESET, 7/9/11 GND, 10/12 +24 V; 2/4 RS485 and 8 AC fault are not used by the MMU3.
  Odd pins make one row, even pins the other, next to the wide gap of the socket; with the gap down pin 1 is top left. KiCad has no two-row CLIK-Mate,
  the footprint is in `hardware/adapter/MINI_MMU.pretty` of the MINI_MMU repository.
- An MMU2S without the PD board works with firmware 3.0.4 (`MMU2S_MMU3_FW3.0.4.hex`), with its own cable: it has the 5 V wire, those of the MMU3 end in another connector and do not fit P1. The factory 1.0.x answers `ok` to `S0`, the printer then
  shows `MMU FW UPDATE NEEDED` (04504), the same as for 3.0.3. An MMU that is silent from the start gives no error until the first command, only a grey `Filament` tile.
- Wire colours of that 5-pin plug, from RESET to 5 V: MMU2S brown, empty, green, white, blue; MMU3 for the MK3S+ brown, black, white, blue, empty. Brown = RESET in both, white and blue move by a pin.
- **MMU cable of the MK3 family**: a 5-pin 2.54 mm plug for the signals (same order as P1) and two separate power wires ending in M4 forks, a board needs two M4 screws for them.
