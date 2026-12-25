# Prusa MINI (Buddy board) and MMU board hardware facts

Source: Buddy-board-MINI-PCB rev 1.0.0 (KiCad `BUDDY_v1.0.0.net/.kicad_pcb/ibom.html`),
MM-control-2.0 rev 0.3, Buddy FW v9.1.0. Re-derive with `scripts/kicad_net_to_json.py`
+ `scripts/conn_pins.py` when a different revision matters.

## Contents
1. MCU and peripherals in use
2. J23 - the free expansion connector
3. Power input and 5 V points
4. Other connectors (4b NFC chip, 4c old secrets, 4d the extruder)
5. MMU board (MM-control rev 0.3)
6. Practical constraints

## 1. MCU and peripherals (BUDDY board, MINI)

- STM32F407VGT6 LQFP100 (U10). Flash 1 MB (bootloader 128 KB), RAM 128 KB + 64 KB CCM.
- USART2 = TMC2209 drivers (single-wire half duplex), USART6 = ESP8266 Wi-Fi (J10),
  **USART1 = free**, routed to J23 (PB6/PB7). `hal_msp.cpp` already has the BUDDY
  USART1 MSP (PB6/PB7 AF7, RX DMA2 Stream2 Channel 4).
- I2C1 (PB8/PB9) = ST25DV64K (U11), the NFC/EEPROM chip holding the config store,
  1k5 pull-ups R28/R29. Never load or drive these pins.
- Filament sensor PB4 (J9). Display 240x320 (`HAS_MINI_DISPLAY`).
- Custom (unsigned) firmware on MINI requires breaking the "appendix" of the Buddy board.

## 2. J23 - free expansion connector

Molex MicroClasp **55932-1010** (1x10, 2.0 mm pitch, shrouded, latch). Mating housing
**Molex 51382-1000** + crimp terminals **56134-9xxx** (51353-xxxx is the dual-row family,
wrong). Ready-made 2.0 mm Dupont wires do NOT fit: ribs between the pins (1.6 mm slots, higher
than the pins, measured on the library 3D model). Without crimping: wires
79758-1002 (300 mm, contacts on both ends, sold by TME, Farnell, RS), or a made-to-order cable from LCSC. Location: board edge right next to the USB-A host port; **pin 1 is on the USB-A
side**; the non-plated peg hole and the "J23" label are at pin 10.

| Pin | Net | Use |
|---|---|---|
| 1 | PE0 (FT, 5 V tolerant) | GPIO, e.g. MMU reset |
| 2 | PB5 (FT) | GPIO, spare |
| 3 | PB6 = USART1_TX | UART TX |
| 4 | PB7 = USART1_RX | UART RX |
| 5 | PB8 = I2C1_SCL | DO NOT USE (config EEPROM bus) |
| 6 | PB9 = I2C1_SDA | DO NOT USE |
| 7, 8 | +3.3 V via ferrite L11 (BLM18KG121) | reference / few mA only |
| 9, 10 | GND | |

- R83 "1k*" (0402) between pins 3 and 4 = optional TX-RX loopback, normally not
  fitted. Check with an ohmmeter (printer off): pin 3 to pin 4 must not read ~1 kOhm.
- FT pins tolerate 5 V only while the board is powered (abs. max VDD + 4 V): use a level
  shifter or ensure both sides power up/down together.

## 3. Power input and 5 V points

- Input: J6 Mini-DIN 4 (KPJX-4S) from the external 24 V / 150 W PSU: pins 2, 4 = +24 V,
  pins 1, 3 and shield = GND.
- J4 faston = raw +24 V from J6; J5 faston = board +24 V (schematic note "power_switch").
  F1 (Keystone 3568 fuse) feeds `24V2` = heater terminals P5/P6, low-side switched by
  Q3/Q4. There is **no free 24 V + GND pair** on the board.
- +5 V appears on J9.1 (filament sensor, via ferrite L23), J7.4 (via L15), USB-A VBUS
  (STMPS2141 power switch U12, enable PE5) and solder jumper JP1 pad 2. No free 5 V pin.
- MINI consumption (forum measurements at the wall): ~40-90 W printing, ~150 W peak
  while heating.

## 4. Other connectors (selection)

| Ref | What |
|---|---|
| J21 | SWD 1x5: 1 SWCLK (PA14), 2 GND, 3 SWDIO (PA13), 4 NRST, 5 SWO (PB3) |
| J1 | BOOT0 jumper: 1 +3V3, 2 BOOT0 (via 4k7), 3 GND |
| J10 | ESP-01 header 2x4 (USART6) |
| J9 | filament sensor: 1 +5 V, 2 PB4 (100 R), 3 GND |
| J20 | USB-A host (flash drive) |
| J2 | micro-USB device |
| J3 | Ethernet RJ45 (LAN8742 PHY) |
| J8 | display, IDC 2x7 |

## 4b. Config EEPROM = NFC chip (ST25DV64K)

- 8192 B. The configuration of the printer lives from **0x0500** up, never write there from outside. 0x0000 to 0x04FF is open for NFC and unused on the MINI.
- `Factory reset` fills all 8192 B with 0xFF (old 4.4.x wiped only the first 2 KB). Anything a foreign firmware (e.g. Prusa Arcade) stores there is gone.
- It is a **tag, not a reader**. It cannot read OpenPrintTag spools; an external reader can set the filament of a slot by `M865`.

## 4c. Old secrets

- The board used to be called A3IDES, useful when searching the history of the firmware.
- J23 was used by the production test: `?uart` checked a TX-RX loop on USART1, `?gpup` the GPIO, `!i2c` the bus. Removed in 4.4.0-beta2.

## 4d. Extruder of the MINI, for anybody who wants to hang something on it

Measured in Prusa's CAD (GitHub `Original-Prusa-MINI`), not on a real one.

- **Where to sense "the gears hold the filament":** the tension screw of the idler (M3x40, head and spring on the free left side) slides 2.6 to 3.7 mm into the body
  when a 1.65 to 1.75 mm filament opens the gears. It also tilts by up to 0.9 mm: better lean something on its head than hang something on it.
- **Free place for an add-on:** the lower left corner. A notch there and the hole of the lower mounting screw (6.5 mm deep, D 6.5, in front of the head of that screw)
  hold a part with nothing unscrewed. Not under the extruder and not on the right: the cable bundle of the head.
- Held on the Z carriage by two M3x25 from the front. The motor does not have to come off.
- The input tube (OD 4) goes 28 mm deep and is clamped by an M3x12 whose head is on the carriage side: take the extruder off to change the tube.
- The right side is taken: the blower of the print head passes 2 mm from it at X = -2, the cable bundle of the head is tied there.
- Sensor board = `MKxS-IR-sensor`, gate EE-SX1103: window 1.2 x 0.4 mm, 3.1 to 4.3 mm above the board. An inverter on the board (Q1, 10k pull-up)
  makes **light passes = signal high, light blocked = signal low**. MINI: high = filament, so light = filament. The chimney of the MK3S and MK3.5 is the other way round.
- `Info > Sensor Info` shows the sensor live: `INS` / `NINS`.

## 5. MMU board MM-control rev 0.3 (MMU2S / MMU3 electronics)

ATmega32U4 (U4), 3x TMC2130, 2x 74HC595. **No 5 V regulator on the board**: logic 5 V
comes in on P1.1, or from the MMU3 **PD board** (buck 24 V -> 5.6 V add-on that fixed the
voltage drop across the P1.1 polyfuse and diode, about 0.6 V). Feeding P1.1 yourself: aim at 5.6 V,
not above 5.8 V, VCC_IO of the TMC2130 stands 5.5 V behind that diode. The board takes about 0.1 A: 5.6 V in leaves 5.0 V, 5.0 V in only 4.4 V.
All three TMC2130 live from that VCC (their own 5 V regulator is bridged), under about 4 V they report `uv_cp`, the MMU firmware 3.x stops under 4.1 V (04307). VCC = P5 pin 2.
Its input levels follow VCC: RX low under 0.2 VCC - 0.1 V, high over 0.2 VCC + 0.9 V.

P1 signal (5 pins, 2.54 mm C-Grid 70543-0004):

| Pin | Signal |
|---|---|
| 1 | +5 V in (PTC F1 150 mA + Schottky D1 SK310) |
| 2 | MMU RX (PD2/RXD1, 22 R) |
| 3 | MMU TX (PD3/TXD1, 22 R) |
| 4 | NC |
| 5 | RESET, AC-coupled: ferrite L5 -> C4 100 nF -> /RESET (R15 10k pull-up, BAS16 clamp). A falling edge from ~5 V resets; a 3.3 V swing is not guaranteed to. |

The inputs are naked, all filtering has to be done outside: RX low under 0.9 V, high over 1.9 V; /RESET somewhere between 1.0 and 4.25 V, 400 ns are enough, and a spike on the wire goes
straight through C4. A motor wire tied along 0.8 m of the cable resets the MMU when the driver is only a 4k7 pull-up (SPICE).

P1 has **no GND** - ground reaches the MMU only through P2 (and ICSP).
P2 power (4 pins): 1, 2 = +24 V (PTC F2 750 mA), 3, 4 = GND.
P5 ICSP 2x3: 1 MISO, 2 +5 V, 3 SCK, 4 MOSI, 5 /RESET (DC, not AC-coupled), 6 GND.
J1 micro-USB: MMU firmware update from PrusaSlicer.
MMU FW motor currents (`lib/Prusa-Firmware-MMU/src/config/config.h`): pulley 230 mA,
selector 530 mA, idler 530 mA (99 mA parked) -> roughly 1-3 W idle, 5-15 W moving.

## 6. Practical constraints for add-ons on J23

- BSS138 as a level shifter: gate to 3.3 V, source to the 3.3 V side, drain to the 5 V side, **the same for both directions**. Turned round it lets 4.4 V into the 3.3 V pin.
  Against the noise of motors: pull-up 1k and 220 R in series to RX, 1 nF to GND at RX and TX, 100 R between the TX of the MMU and its capacitor (its pin gives
  78 mA at every edge without it, 40 are allowed), 220 R in series and 100 nF to GND at RESET. In SPICE as good as the 5 V pins of the original Einsy,
  a chip (SN74LVC1T45) is no better and must not get more than 5.5 V.
- Level shifting 3.3 V <-> 5 V: BSS138 4-channel module (LV = J23.7, HV = 5 V, 2 mA is enough)
  plus 1 kOhm series resistors on the J23 side limit back-feeding to ~3 mA when one side
  is unpowered.
- Grounding: GND belongs into the J23 cable (J23.9). With 24 V taken from the printer add a second, thick
  one: a ring terminal under an M3 screw of the board. If the only ground falls out while 24 V stays
  connected, the current goes home through the UART pins of the processor.
- Connect / disconnect cables only with everything powered off.
