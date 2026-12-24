# Buddy I/O bible

Everything that goes in or out of the Prusa **Buddy** board in the Original Prusa MINI / MINI+:
STM32F407VGT6 (LQFP100), stock firmware **9.2.0**.
One wrong pin here and somebody's board goes to the eternal škopek, so every pin table is generated
from the netlist by a script and nothing in them was typed from memory.

**Is this your board?** Probably a younger sister of it. The tables come from rev 1.0.0, the only one Prusa has published, and most
printers have a higher number. Yours is printed next to the processor and shown in `Info > Version Info`.

- **Pins the firmware uses are the same on all revisions.** One firmware runs on all of them and its source says so
  (`hwio_buddy_2209_02.cpp`: "no pins whose configuration changes between HW revisions on this board").
- **The rest can differ:** free pins, J23 pins 1 to 4, small resistors, positions of parts. Measure before you solder,
  [section 11](#11-open-points) says where to put the probes.

**How far to trust a line**

| Mark | Meaning |
|---|---|
| (none) | from the netlist, the PCB file or a firmware file named next to it |
| [D] | datasheet or vendor fact found by web search, linked in [Sources](#sources) |
| [M] | from memory, **not confirmed**. Check it before you bet a board on it |
| `*` after a value (`1k*`) | marked with an asterisk in the schematic, most likely not populated ([open point 2](#11-open-points)) |

Nothing in this document was tested on real hardware.

## Contents

1. [The 60-second version](#1-the-60-second-version)
2. [Board map](#2-board-map)
3. [Pinouts](#3-pinouts): [J23](#31-j23-free-expansion-connector) and [every other connector](#32-all-other-connectors)
4. [MCU pin table](#4-mcu-pin-table)
5. [Power](#5-power)
6. [Switched outputs](#6-switched-outputs)
7. [Analog inputs](#7-analog-inputs)
8. [The NFC chip](#8-the-nfc-chip)
9. [Debug and flashing](#9-debug-and-flashing)
10. [Things you could hang on it](#10-things-you-could-hang-on-it)
11. [Open points](#11-open-points) and [discrepancies](#discrepancies)

## 1. The 60-second version

**The three most useful free things**

| What | Where | Why it is betelný |
|---|---|---|
| Four free 3.3 V GPIOs, two of them a real UART | J23 pins 1 to 4 | no 9.2.0 code reads or drives them; 3.3 V and GND sit on the same connector |
| A protected analog input | J7 pin 1 (PA6) | pull-up, filter and clamp are fitted, the ADC samples it all day and nobody looks |
| 1280 bytes of phone-writable NFC memory | U11, antenna on J11 | the firmware opens this area for NFC at every boot and never uses it; you only add a coil |

Need one more pin? **PB3** is a free GPIO too. It hides on the debug connector: J21 pin 5, silk `SWO`.

**What kills the board**

| Do not | Because |
|---|---|
| let 24 V touch any logic pin | J4, J5, P5.2 and P6.2 are live all the time; J4 and J5 have no fuse in front of them |
| drive J23.1 to J23.4 with 5 V | the pins go straight to the MCU. The limit is VDD + 4 V [D], so with the printer **off** 5 V is already over it |
| touch J23.5 and J23.6 | they are the config EEPROM bus. A short or a foreign device means red screens 12311 to 12313 and possibly lost settings |
| feed anything **into** J23.7 / J23.8 | they are outputs of the MCU's own 3.3 V rail |
| bridge JP1 | it ties the USB 5 V of your PC to the printer's 5 V rail |
| plug or unplug motors, heaters or your own board under power | especially the motor connectors P7 to P10 |

## 2. Board map

105 x 70 mm, 6 copper layers, 1.6 mm. Coordinates are millimetres from the top left corner, component
side up, so that `PRUSA Buddy` reads normally; x goes right, y goes down.
The four edges are called by what lives there, because "left" depends on how much you had to drink.

```text
 x=0                          DISPLAY EDGE (y=0)                          x=105
  +--[J7]---[J9]---[P1]---[P2]----[   J8   ]------------------[  J3 RJ45  ]==
  |  Z probe filam. print  hotend  display                       Ethernet   |
  | o               [ J21 SWD ]                               o             |
 [P9  E]                                          F3 (3A)  J5   J4  [ J6 24V ]==
 [P10 Y]              U10 MCU          U3 5V                                |
 [P8  X]                               U4 3V3                               |  POWER
 [P7  Z]    J1    |appendix|                      F1 (7.5A) [P5 heater][P6 bed] EDGE
  | MOTOR  BOOT0            JP1(back)  J11 U11                              |
  | EDGE  o                              NFC                              o |
  +------[SW1]--[J2]---[J10]--[J20]--[  J23  ]-----[P3][P4]-----------------+
         reset  uUSB   ESP   USB-A   free I/O      thermistors
                               USB EDGE (y=70)              o = M3 hole, GND
```

| Ref | What | Part | Pins | Pin 1 at x, y | Last pin at x, y | Where | Mating part |
|---|---|---|---|---|---|---|---|
| J23 | free expansion connector | Molex 55932-1010, 2.0 mm | 10 | 59.2, 66.7 | 77.2, 66.7 | USB edge, between J20 (pin 1 side) and P3 | housing 51382-1000, terminals 56134 [D] |
| J1 | BOOT0 jumper | 2.54 mm pin header | 3 | 33.7, 54.9 | 33.7, 49.8 | inside, left of the appendix, near U2 | 2.54 mm jumper |
| J2 | micro-USB (device) | Molex 105017-0001 | 6 | 35.4, 65.9 | 39.2, 65.9 | USB edge, between SW1 and J10 | micro-USB B |
| J3 | Ethernet RJ45 | HR911105A, magnetics inside | 12 | 90.9, 14.8 | 94.2, 18.1 | display edge, right corner, opens to the power edge | RJ45 |
| J4 | faston: power switch, input side | faston tab 4.8 x 0.8 mm | 1 | 86.6, 34.0 | - | inside, between J5 and J6 | 4.8 mm faston receptacle |
| J5 | faston: power switch, board side | faston tab 4.8 x 0.8 mm | 1 | 80.1, 29.0 | - | inside, between F3 and J4 | 4.8 mm faston receptacle |
| J6 | 24 V input (Mini-DIN 4) | KPJX-4S, 48 V 7.5 A max (schematic) | 9 | 93.4, 31.8 | 100.6, 36.7 | power edge, below J3 | not proven |
| J7 | MINDA / PINDA Z probe | Molex 70543-0003, 2.54 mm | 4 | 2.6, 3.1 | 10.2, 3.1 | display edge, left corner | housing 70066, terminals 70058 [D] |
| J8 | display and knob | IDC box header 302-S141, 2.54 mm | 14 | 46.3, 6.5 | 61.5, 4.0 | display edge, middle, right of P2 | 14-pin IDC socket |
| J9 | filament sensor | Molex 70543-0002, 2.54 mm | 3 | 15.5, 3.1 | 20.6, 3.1 | display edge, between J7 and P1 | housing 70066, terminals 70058 [D] |
| J10 | ESP-01 Wi-Fi socket | 2x4 female socket, 2.54 mm | 8 | 43.7, 59.1 | 46.3, 66.7 | USB edge, left of J20 | ESP-01 module |
| J11 | NFC antenna (U.FL) | Molex 73412-0114, U.FL | 2 | 59.7, 61.5 | 58.2, 63.0 | inside, above J23, next to U11 | U.FL plug |
| J20 | USB-A host (flash drive) | Molex 67329-8000 | 5 | 54.4, 57.7 | 49.7, 64.8 | USB edge, between J10 and J23 | USB-A |
| J21 | SWD debug | 2.54 mm pin header | 5 | 33.7, 15.8 | 43.9, 15.8 | inside, below P1, P2 and J8, above U10 | 2.54 mm sockets |
| JP1 | solder jumper USB 5 V to board 5 V (back side) | solder pads | 2 | 49.7, 54.9 | 49.7, 53.4 | **back side**, above J20 | - |
| P1 | print fan (silk "FAN MODEL") | Molex 70543-0002, 2.54 mm | 3 | 26.0, 3.1 | 31.0, 3.1 | display edge, between J9 and P2 | housing 70066, terminals 70058 [D] |
| P2 | hotend fan (silk "FAN HEATER") | Molex 70543-0002, 2.54 mm | 3 | 37.9, 3.1 | 37.9, 8.2 | display edge, between P1 and J8, runs inward | housing 70066, terminals 70058 [D] |
| P3 | nozzle thermistor (silk "TEMP HEATER") | Molex 70543-0001, 2.54 mm | 2 | 85.8, 67.1 | 83.2, 67.1 | USB edge, between J23 and P4 | housing 70066, terminals 70058 [D] |
| P4 | bed thermistor (silk "TEMP BED") | Molex 70543-0001, 2.54 mm | 2 | 93.7, 67.1 | 91.1, 67.1 | USB edge, right of P3 | housing 70066, terminals 70058 [D] |
| P5 | nozzle heater (silk "HEATER") | TBG-5-PW-2P, 5.08 mm | 2 | 82.1, 52.7 | 87.2, 52.7 | power side, above P3 | not proven, open point 8 |
| P6 | heated bed (silk "HEAT BED") | TBG-5-PW-2P, 5.08 mm | 2 | 95.4, 52.7 | 100.5, 52.7 | power edge, above P4 | not proven, open point 8 |
| P7 | motor Z | Molex 70543-0003, 2.54 mm | 4 | 3.2, 66.8 | 3.2, 59.2 | motor edge, bottom corner | housing 70066, terminals 70058 [D] |
| P8 | motor X | Molex 70543-0003, 2.54 mm | 4 | 3.2, 53.2 | 3.2, 45.6 | motor edge, third | housing 70066, terminals 70058 [D] |
| P9 | motor E | Molex 70543-0003, 2.54 mm | 4 | 3.2, 26.3 | 3.2, 18.7 | motor edge, top | housing 70066, terminals 70058 [D] |
| P10 | motor Y | Molex 70543-0003, 2.54 mm | 4 | 3.2, 39.8 | 3.2, 32.2 | motor edge, second | housing 70066, terminals 70058 [D] |

Notes:

- Mating parts are listed only where there is evidence. J23: Molex documents 51382 housings and 56134
  crimp terminals for the 55932 header, 3 A per contact with 22 AWG [D]. Nothing else goes in, not even Dupont
  wires for 2.0 mm: there are ribs between the pins, higher than the pins. SL headers 70543: 70066 housing
  with 70058 terminals [D] (one distributor lists 70600 housings instead, so compare the latch).
- J12 to J15 are fiducials. J16 to J19 are the four M3 mounting holes: plated, on **GND**. A metal screw is
  a ground contact, handy for a ring terminal and nasty for a stray 24 V wire.
- There are no test points in the netlist. Not one. Čurina for whoever has to debug it.

## 3. Pinouts

File names used below: `hwio_pindef.h` = `src/common/hwio_pindef.h` (names in backticks like `zMin`),
`peripherals.cpp` and `hal_msp.cpp` = `src/device/stm32f4/`. "Direct" means no resistor between the pin and
the MCU. All logic is 3.3 V unless a row says otherwise.

### 3.1 J23, free expansion connector

The one Prusa put on the board, wired up properly and then forgot like an umbrella in a šalina.
Molex MicroClasp 55932-1010, 1x10, 2.0 mm, shrouded. **Pin 1 is next to the USB-A port.** The `J23`
label and the plastic peg are at the pin 10 end.

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `/CPU/PE0` | PE0 | `WP1_Pin`: set to input, no pull, never read or written. FREE | direct to the MCU, no resistor, no ESD part. Floats |
| 2 | `/CPU/PB5` | PB5 | `WP2_Pin`: set to input, no pull, never read or written. FREE | direct to the MCU, no resistor, no ESD part. Floats |
| 3 | `/CPU/TX_1` | PB6 | USART1_TX, pin setup exists, nobody calls it. FREE | direct. R83 1k* to pin 4 (should be unpopulated) |
| 4 | `/CPU/RX_1` | PB7 | USART1_RX, pin setup exists, nobody calls it. FREE | direct. R83 1k* to pin 3 (should be unpopulated) |
| 5 | `/CPU/PB8_SCL` | PB8 | I2C1_SCL 400 kHz, config EEPROM U11. **DO NOT USE** | 1k5 pull-up to 3.3 V (R28) |
| 6 | `/CPU/PB9_SDA` | PB9 | I2C1_SDA 400 kHz, config EEPROM U11. **DO NOT USE** | 1k5 pull-up to 3.3 V (R29) |
| 7 | `Net-(J23-Pad7)` | - | - | +3.3 V via ferrite L11, shared with pin 8. Output only |
| 8 | `Net-(J23-Pad7)` | - | - | same net as pin 7 |
| 9 | `GND` | - | - | GND |
| 10 | `GND` | - | - | GND |

**What the four free pins can do** (source: `lib/Arduino_Core_Buddy/variants/BUDDY_F407VET6_2209/PeripheralPins.c`)

| Function | Pin 1, PE0 | Pin 2, PB5 | Pin 3, PB6 | Pin 4, PB7 |
|---|---|---|---|---|
| GPIO, in and out | yes | yes | yes | yes |
| Interrupt | EXTI0, own vector, line free | EXTI5, line free | EXTI6, line free | EXTI7, line free |
| UART | none | none | USART1_TX (AF7) | USART1_RX (AF7) |
| PWM | none (TIM4_ETR input only [M]) | TIM3_CH2 (AF2) | TIM4_CH1 (AF2) | TIM4_CH2 (AF2) |
| SPI | none | SPI1_MOSI (AF5), SPI3_MOSI (AF6) | none | none |
| CAN | none | CAN2_RX (AF9) | CAN2_TX (AF9) | none |
| I2C | none | none | I2C1_SCL (AF4), see below | I2C1_SDA (AF4), see below |

**What a GPIO can be set to** (true for every GPIO of the MCU, so it is not in the table). Two different things, easy to mix up
after the third beer:

| Pin is an | You choose | Meaning |
|---|---|---|
| **input** | floating, pull-up or pull-down | who decides when nobody drives the wire: nobody / it goes to 3.3 V / it goes to GND. The internal resistor is about 40k [M] |
| **output** | push-pull or **open drain** | push-pull drives both 3.3 V and GND. Open drain only pulls to GND and otherwise lets go, somebody else has to pull the wire up |

So "does it float, or go up, or down" is the *pull* setting of an input. Open drain is a type of *output*, good for wires shared by more
chips. During reset and until the firmware starts, all four pins are **floating inputs**.

- **TIM3** also runs the heaters at 20 Hz. PB5 can have its own duty cycle, never its own frequency.
- **TIM4** is idle on the MINI (`hw_tim4_init()` is called only with `HAS_PUPPIES`): any frequency you like on
  PB6 and PB7, at the price of the UART.
- **SPI1** is completely unused by the firmware. SPI1_SCK can come out on PB3 (J21.5).
- **CAN2** needs an external transceiver, and `HAL_CAN_MODULE_ENABLED` is commented out in
  `include/stm32f4_hal/stm32f4xx_hal_conf.h`.
- **EXTI5 to EXTI7** share one interrupt vector with the Z probe (EXTI8). PE0 has its own.
- **I2C1** is already busy with the EEPROM on PB8/PB9. A second bus on PB6/PB7 has to be bit-banged.
- **Trap:** xBuddy code uses PE0 as UART8_RX. The STM32F407 has no UART8, do not copy that part.
- **USART1:** `hal_msp.cpp` sets up PB6/PB7 (AF7, internal pull-ups, RX on DMA2 Stream 2 channel 4), but
  `interrupts_BUDDY.cpp` has no handler for that DMA stream or for USART1. Whoever wakes it up must add them.

**Limits**

| Limit | Value |
|---|---|
| Levels | 3.3 V CMOS |
| Input, printer powered | absolute maximum VDD + 4 V [D]; design for 3.3 V |
| Input, printer off | absolute maximum 4 V, because VDD is 0 V. A powered 5 V accessory violates it |
| Clamping | FT pins have no clamp to VDD, positive injection current is not allowed (0 mA) [D] |
| Current per GPIO | plan 8 mA or less; absolute maximum 25 mA [M] |
| 3.3 V, pins 7 and 8 together | plan 50 mA or less, reasoning in [section 5](#5-power) |
| At reset and in stock 9.2.0 | pins 1 to 4 float. Anything that must be in a known state needs its own pull resistor |

**What was J23 for?** The board was called A3IDES before it was called Buddy, and the first public firmware (December 2019, commit `b57b2abc3`) still knew the
answer, or most of it:

| Trace | What it did | When it disappeared |
|---|---|---|
| tester command `?uart` (`src/common/putslave.c`) | sends one character out of USART1 and expects it back. It passes only when **TX and RX are joined: J23.3 to J23.4** | v4.4.0-beta2, "Remove PUT from FW" |
| tester command `?gpup`, `?gpio` | reads any pin, with a pull-up if wanted: good for J23.1 and J23.2 | the same |
| tester command `!i2c` | writes to a device at the strange address 0x02 on I2C1. Not our EEPROM, so probably something in the test jig on J23.5 and .6 | the same |
| names `WP1`, `WP2` for PE0 and PB5 | nothing. Nobody ever used them and nobody wrote down what WP means | still there |
| G-code `R1 <command>` (`R.cpp`) | passed G-code to a **second printer** over USART1. Never switched on for the MINI | v6.1.0 |

So: a test connector for the production line, one plug with a loop between TX and RX and something on I2C. The code never says "J23", that part is our deduction. It also explains
the strange R83, 1k between TX and RX: the same loop without a plug. The tester itself talked over the ESP socket (USART6), not over J23.

### 3.2 All other connectors

#### J1, BOOT0 jumper

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `+3V3` | - | - | +3.3 V rail, no series part |
| 2 | `Net-(J1-Pad2)` | BOOT0 (indirect) | BOOT0 strap, read by the MCU at reset only | 4k7 (R85) to BOOT0. BOOT0 is also tied to GND through the appendix (section 9) |
| 3 | `GND` | - | - | GND |

#### J2, micro-USB (device)

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C87-Pad1)` | PA9 (indirect) | not read (`fsVBUSSens` is defined, nobody uses it) | USB 5 V from the PC. Divider R20 2k / R19 1k gives 1.67 V on PA9. ESD D10. Isolated from the board +5 V while JP1 is open |
| 2 | `USB-FS_N` | PA11 | USB device (CDC serial), OTG_FS | direct, ESD D10 |
| 3 | `USB-FS_P` | PA12 | USB device (CDC serial), OTG_FS | direct, ESD D10 |
| 4 | `Net-(D11-Pad2)` | PA10 (indirect) | not configured, free | 1k (R21) + ferrite L8, ESD D11 (ESDA6V1L) |
| 5 | `GND` | - | - | GND |
| 6 | `Net-(J2-Pad6)` | - | - | shield, to GND via ferrite L9 |

#### J3, Ethernet RJ45

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `/ETHERNET/TD_P` | - | Ethernet, LAN8742A TXP | 49.9R to PHY 3.3 V, ESD U13 |
| 2 | `/ETHERNET/TD_N` | - | Ethernet, TXN | 49.9R to PHY 3.3 V, ESD U13 |
| 3 | `/ETHERNET/RD_P` | - | Ethernet, RXP | 49.9R to PHY 3.3 V, ESD U13 |
| 4 | `Net-(C102-Pad1)` | - | - | transformer centre tap, PHY 3.3 V (via L10) |
| 5 | `Net-(C102-Pad1)` | - | - | transformer centre tap, PHY 3.3 V (via L10) |
| 6 | `/ETHERNET/RD_N` | - | Ethernet, RXN | 49.9R to PHY 3.3 V, ESD U13 |
| 8 | `Net-(J3-Pad13)` | - | - | shield net, to GND via ferrite L17 |
| 9 | `/ETHERNET/ETH_LED2` | - | driven by the PHY (LED2) | green LED anode, 10k to GND (R84, PHY strap) |
| 10 | `Net-(J3-Pad10)` | - | - | green LED cathode, 620R to GND (R94) |
| 11 | `Net-(J3-Pad11)` | - | - | yellow LED cathode, 620R to GND (R95) |
| 12 | `/ETHERNET/ETH_LED1` | - | driven by the PHY (LED1) | yellow LED anode, 10k to GND (R96, PHY strap) |
| 13 | `Net-(J3-Pad13)` | - | - | shield, to GND via ferrite L17 |

Pad 7 of the jack exists on the board and has no net.

#### J4, faston: power switch, input side

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(J4-Pad1)` | - | - | raw +24 V from J6, before the power switch. NO FUSE on the board in front of it |

**WARNING:** live as soon as the PSU is plugged in, power switch or not.

#### J5, faston: power switch, board side

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `+24V` | - | - | +24 V after the power switch, before F1 and F3. NO FUSE on the board in front of it |

**WARNING:** no fuse between the PSU and this tab.

#### J6, 24 V input (Mini-DIN 4)

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `GND` | - | - | GND |
| 2 | `Net-(J4-Pad1)` | - | - | raw +24 V, unfused, to J4 |
| 3 | `GND` | - | - | GND |
| 4 | `Net-(J4-Pad1)` | - | - | raw +24 V, unfused, to J4 |
| 5 | `GND` | - | - | GND (shell) |
| 6 | `GND` | - | - | GND (shell) |
| 7 | `GND` | - | - | GND (shell) |
| 8 | `GND` | - | - | GND (shell) |
| 9 | `GND` | - | - | GND (shell) |

#### J7, MINDA / PINDA Z probe

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(J7-Pad1)` | PA6 (indirect) | ADC1_IN6 `pinda_T`: sampled by DMA, value never used. FREE analog input | 4k7 pull-up to 3.3 V (R58) at the pin, then 1k8 + 1k8 (R56, R55), BAV99W clamp to 3.3 V/GND, 100 nF. 0 to 3.3 V only |
| 2 | `Net-(J7-Pad2)` | PA8 (indirect) | `zMin`, MINDA Z probe, input + pull-up, EXTI8 | 100R (R57), 10k pull-up to **5 V** (R54), 100 nF, clamp to 5 V/GND. Idles at 5 V, about 1 ms rise time |
| 3 | `Net-(J7-Pad3)` | - | - | GND via ferrite L14 |
| 4 | `Net-(J7-Pad4)` | - | - | +5 V via ferrite L15, always on |

#### J8, display and knob

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C63-Pad1)` | - | - | +5 V via ferrite L16, 100 nF |
| 2 | `Net-(J8-Pad2)` | PC9 (indirect) | `displayCs` | 100R (R42), clamp to 5 V/GND |
| 3 | `Net-(J8-Pad3)` | PE12 (indirect) | `jogWheelENC`, knob button, input + pull-up | 100R (R22), clamp to 5 V/GND |
| 4 | `Net-(J8-Pad4)` | PC8 (indirect) | `displayRst` | 100R (R89), clamp to 5 V/GND |
| 5 | `Net-(J8-Pad5)` | PE15 (indirect) | `jogWheelEN1`, encoder, input + pull-up | 100R (R23), clamp to 5 V/GND |
| 6 | `Net-(J8-Pad6)` | PD11 (indirect) | `displayRs` (data/command) | 100R (R90), clamp to 5 V/GND |
| 7 | `Net-(J8-Pad7)` | PE13 (indirect) | `jogWheelEN2`, encoder, input + pull-up | 100R (R41), clamp to 5 V/GND |
| 8 | `Net-(J8-Pad8)` | PB10 (indirect) | SPI2_SCK, 21 MHz | 510R (R91), clamp to 5 V/GND |
| 9 | `Net-(J8-Pad9)` | NRST (indirect) | MCU reset, from the button on the display | 100R (R63), 100 nF, clamp to 3.3 V/GND. Pull low = the printer resets |
| 10 | `Net-(J8-Pad10)` | PC3 (indirect) | SPI2_MOSI | 330R (R93), clamp to 5 V/GND |
| 11 | `GND` | - | - | GND |
| 12 | `Net-(J8-Pad12)` | PC2 (indirect) | SPI2_MISO | 100R (R69), clamp to 5 V/GND |
| 13 | `GND` | - | - | GND |
| 14 | `Net-(J8-Pad14)` | PA0 (indirect) | TIM2_CH1, buzzer PWM | 100R (R70), clamp to 5 V/GND, 3.3 V logic |

#### J9, filament sensor

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(J9-Pad1)` | - | - | +5 V via ferrite L23, always on |
| 2 | `Net-(J9-Pad2)` | PB4 (indirect) | `fSensor`, filament sensor. The driver flips the internal pull-up/pull-down to detect an unplugged sensor | 100R (R18), clamp to 5 V/GND, no pull-up on the board |
| 3 | `Net-(J9-Pad3)` | - | - | GND via ferrite L25 |

#### J10, ESP-01 Wi-Fi socket

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `/PERIPHERALS/ESP-Rx` | PC6 | USART6_TX, to ESP RX | direct, 3.3 V |
| 2 | `+3V3` | - | - | +3.3 V rail direct (ESP VCC) |
| 3 | `/PERIPHERALS/ESP-GPIO0` | PE6 | output, high; low = ESP boots into its flasher | direct, 3.3 V |
| 4 | `/PERIPHERALS/ESP-RST` | PC13 | output, ESP reset, low = reset | direct, 3.3 V. PC13: 3 mA max, 2 MHz max |
| 5 | `Net-(J10-Pad5)` | - | - | not connected (ESP GPIO2) |
| 6 | `+3V3` | - | - | +3.3 V rail direct (ESP CH_PD) |
| 7 | `GND` | - | - | GND |
| 8 | `/PERIPHERALS/ESP-Tx` | PC7 | USART6_RX, from ESP TX | direct, 3.3 V |

#### J11, NFC antenna (U.FL)

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C49-Pad2)` | - | NFC antenna AC1 | to U11.3. C49 10 pF* across the pair |
| 2 | `Net-(C49-Pad1)` | - | NFC antenna AC0 | to U11.2. This is the connector SHELL and it is NOT GND |

**WARNING:** do not connect the U.FL shell to GND.

#### J20, USB-A host (flash drive)

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C115-Pad1)` | PE5 (indirect) | switched by `hsUSBEnable` (PE5, low = on) | +5 V via U12 (500 mA switch) and ferrite L27, 4.7 uF, ESD D22 |
| 2 | `USB-HS_N` | PB14 | USB host (flash drive), OTG_HS in FS mode | direct, ESD D22 |
| 3 | `USB-HS_P` | PB15 | USB host (flash drive), OTG_HS in FS mode | direct, ESD D22 |
| 4 | `GND` | - | - | GND |
| 5 | `Net-(J20-Pad5)` | - | - | shield, to GND via ferrite L48 |

#### J21, SWD debug

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `/CPU/SWCLK` | PA14 | SWCLK, not touched by the firmware | direct |
| 2 | `GND` | - | - | GND |
| 3 | `/CPU/SWDIO` | PA13 | SWDIO, not touched by the firmware | direct, but SHORTED TO GND through the appendix until you break it |
| 4 | `/CPU/NRST` | NRST | MCU reset | 100 nF + 100 nF, 1k to the button and 10k pull-up, clamp to 3.3 V |
| 5 | `/CPU/SWO` | PB3 | not configured. FREE GPIO | direct, no protection |

No supply pin on this header, see [section 9](#9-debug-and-flashing).

#### JP1, solder jumper USB 5 V to board 5 V (back side)

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C87-Pad1)` | - | - | USB 5 V from the PC (J2.1) |
| 2 | `+5V` | - | - | board +5 V. Bridging the pads ties the PC to the printer supply: leave open |

**WARNING:** leave it open.

#### P1, print fan (silk "FAN MODEL")

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(L1-Pad2)` | PE11 (indirect) | `fanPrintPwm`, print fan, M106/M107 | LOW SIDE switch Q1 (MMBF170) via L1. LED D3 + 2k2 pulls it to 5 V when off. No flyback diode |
| 2 | `Net-(C51-Pad1)` | - | - | +5 V via ferrite L3, always on, 100 nF |
| 3 | `Net-(D5-Pad1)` | PE10 (indirect) | `fanPrintTach`, input + pull-up | blocking diode D5 (BAT54K, 40 V) + 1k8 pull-up to 5 V: only a pull to GND is seen. Then 1k8 (R7), clamp to 5 V/GND |

#### P2, hotend fan (silk "FAN HEATER")

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(L2-Pad2)` | PE9 (indirect) | `fanHeatBreakPwm`, hotend fan, automatic above 45 C | LOW SIDE switch Q2 (MMBF170) via L2. LED D4 + 2k2 pulls it to 5 V when off. No flyback diode |
| 2 | `Net-(C62-Pad1)` | - | - | +5 V via ferrite L4, always on, 100 nF |
| 3 | `Net-(D6-Pad1)` | PE14 (indirect) | `fanHeatBreakTach`, input + pull-up | blocking diode D6 (BAT54K, 40 V) + 1k8 pull-up to 5 V: only a pull to GND is seen. Then 1k8 (R8), clamp to 5 V/GND |

#### P3, nozzle thermistor (silk "TEMP HEATER")

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(P3-Pad1)` | PC0 (indirect) | ADC1_IN10 `hotend_T`, nozzle thermistor (table 5) | 4k7 pull-up to 3.3 V (R13) at the pin, then 2k37 + 2k37 (R12, R11), clamp to 3.3 V/GND, 100 nF |
| 2 | `Net-(L5-Pad2)` | - | - | GND via ferrite L5 |

#### P4, bed thermistor (silk "TEMP BED")

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(P4-Pad1)` | PA4 (indirect) | ADC1_IN4 `heatbed_T`, bed thermistor (table 1) | 4k7 pull-up to 3.3 V (R16) at the pin, then 2k37 + 2k37 (R15, R14), clamp to 3.3 V/GND, 100 nF |
| 2 | `Net-(L6-Pad2)` | - | - | GND via ferrite L6 |

#### P5, nozzle heater (silk "HEATER")

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(D12-Pad2)` | PB1 (indirect) | TIM3_CH4, nozzle heater, 20 Hz PWM | LOW SIDE switch Q3 (PSMN2R6-40YS). Flyback diode D12 (3 A) to pin 2. LED D13 |
| 2 | `24V2` | - | - | +24 V after F1 (7.5 A), ALWAYS LIVE |

**WARNING:** pin 2 is live with the heater off.

#### P6, heated bed (silk "HEAT BED")

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(D14-Pad2)` | PB0 (indirect) | TIM3_CH3, bed heater, 20 Hz PWM | LOW SIDE switch Q4 (PSMN2R6-40YS). Flyback diode D14 (3 A) to pin 2. LED D15 |
| 2 | `24V2` | - | - | +24 V after F1 (7.5 A), ALWAYS LIVE |

**WARNING:** pin 2 is live with the heater off.

#### P7, motor Z

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C64-Pad2)` | - | Z motor, U6 OB2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 2 | `Net-(C65-Pad2)` | - | Z motor, U6 OB1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 3 | `Net-(C66-Pad2)` | - | Z motor, U6 OA1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 4 | `Net-(C67-Pad2)` | - | Z motor, U6 OA2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |

P7 to P10 carry chopped 24 V from +24VMOT. Firmware currents: X, Y, Z 350 mA, E 400 mA RMS (`Configuration_MINI_adv.h`); the schematic rates the drivers 1.2 A. UART addresses Z 0, X 1, E 2, Y 3.

#### P8, motor X

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C68-Pad2)` | - | X motor, U7 OB2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 2 | `Net-(C69-Pad2)` | - | X motor, U7 OB1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 3 | `Net-(C70-Pad2)` | - | X motor, U7 OA1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 4 | `Net-(C71-Pad2)` | - | X motor, U7 OA2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |

#### P9, motor E

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C94-Pad2)` | - | E motor, U8 OB2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 2 | `Net-(C95-Pad2)` | - | E motor, U8 OB1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 3 | `Net-(C96-Pad2)` | - | E motor, U8 OA1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 4 | `Net-(C97-Pad2)` | - | E motor, U8 OA2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |

#### P10, motor Y

| Pin | Net | MCU pin | Firmware 9.2.0 | Electrical |
|---|---|---|---|---|
| 1 | `Net-(C98-Pad2)` | - | Y motor, U9 OB2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 2 | `Net-(C99-Pad2)` | - | Y motor, U9 OB1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 3 | `Net-(C100-Pad2)` | - | Y motor, U9 OA1 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |
| 4 | `Net-(C101-Pad2)` | - | Y motor, U9 OA2 | 24 V chopper output, ferrite in series, 1 nF to GND. Never unplug or plug under power |

## 4. MCU pin table

U10, STM32F407VGT6, all 100 pins. "Not configured" means that no 9.2.0 source file touches the pin.

**The short answer.**

| Group | Pins |
|---|---|
| Unused and on a connector | PE0, PB5, PB6, PB7 (J23.1 to J23.4), PA6 (J7.1, analog), PB3 (J21.5), PA10 (J2.4, through 1k) |
| Unused and **not routed anywhere** | PC14, PC15, PE7. No copper, only a leg of the chip: [battlefield pins](#battlefield-pins) |
| Wired to something, ignored by the firmware | PE4, PE8, PB2, PD6, PA9, PA3 |

"Reachable at" is `connector.pin (what is printed next to it)`. J2, J10, J20 and J23 and the chips have only their number on the board, there the
bracket says what it is. Most of the names are printed on the **back** of the board; `RESET`, `HEATER`, `HEAT BED`, `USB OVER.` and the pin names
of J21 are on the front.

| # | Pin | Net | Firmware 9.2.0 | Reachable at | Free? |
|---|---|---|---|---|---|
| 1 | PE2 | `/CPU/PE2_X-Diag` | `xDiag`, sensorless homing/crash, EXTI2 | U7 (driver X) only | used |
| 2 | PE3 | `/CPU/PE3_Z-Diag` | `zDiag`, EXTI3 | U6 (driver Z) only | used |
| 3 | PE4 | `/CPU/PE4_USB-HS-OVERCURRENT` | set to input, never read (USB switch fault) | U12.3 (USB-A power switch), LED D17 (USB OVER.) | routed, ignored by the firmware |
| 4 | PE5 | `/CPU/PE5_USB-HS-PWR-EN` | `hsUSBEnable`, low = USB-A power on | U12.4 (USB-A power switch) | used |
| 5 | PE6 | `/PERIPHERALS/ESP-GPIO0` | ESP GPIO0, output high | J10.3 (ESP Wi-Fi) | used |
| 6 | VBAT | `+3V3` | backup supply, on +3V3 | - | power |
| 7 | PC13 | `/PERIPHERALS/ESP-RST` | ESP reset, output. 3 mA max | J10.4 (ESP Wi-Fi) | used |
| 8 | PC14 | `Net-(U10-Pad8)` | nothing | leg of U10 only, [see below](#battlefield-pins) | unused, NOT ROUTED |
| 9 | PC15 | `Net-(U10-Pad9)` | nothing | leg of U10 only, [see below](#battlefield-pins) | unused, NOT ROUTED |
| 10 | VSS | `GND` | ground | - | power |
| 11 | VDD | `+3V3` | supply | - | power |
| 12 | PH0 | `Net-(C105-Pad1)` | HSE crystal 12 MHz | Y2 (crystal) | used |
| 13 | PH1 | `Net-(C104-Pad1)` | HSE crystal 12 MHz | Y2 (crystal) | used |
| 14 | NRST | `/CPU/NRST` | reset | SW1 (RESET), J21.4 (SWD), J8.9 (LCD) | used |
| 15 | PC0 | `/CPU/PC0_THERM-0` | ADC1_IN10, nozzle thermistor | P3.1 (TEMP HEATER) | used |
| 16 | PC1 | `/ETHERNET/ETH_RMII_MDC` | ETH MDC | U1 (Ethernet PHY) | used |
| 17 | PC2 | `/PERIPHERALS/MISO2` | SPI2_MISO, display | J8.12 (LCD) | used |
| 18 | PC3 | `/PERIPHERALS/MOSI2` | SPI2_MOSI, display | J8.10 (LCD) | used |
| 19 | VDD | `+3V3` | supply | - | power |
| 20 | VSSA | `GND` | analog ground | - | power |
| 21 | VREF+ | `/CPU/VREF+` | ADC reference, 0R to VDDA | - | power |
| 22 | VDDA | `/CPU/VDDA` | analog supply, +3V3 via L47 | - | power |
| 23 | PA0 | `/PERIPHERALS/LCD-BUZZER` | TIM2_CH1, buzzer | J8.14 (LCD) | used |
| 24 | PA1 | `/ETHERNET/ETH_RMII_REF_CLK` | ETH REF_CLK | U1 (Ethernet PHY) | used |
| 25 | PA2 | `/ETHERNET/ETH_RMII_MDIO` | ETH MDIO | U1 (Ethernet PHY) | used |
| 26 | PA3 | `/POWER/BED_MON` | ADC1_IN3 `heatbed_U`: 24 V monitor, sampled, value never used | R78/R82 divider | routed, ignored by the firmware |
| 27 | VSS | `GND` | ground | - | power |
| 28 | VDD | `+3V3` | supply | - | power |
| 29 | PA4 | `/CPU/PA4_THERM-1` | ADC1_IN4, bed thermistor. Not 5 V tolerant | P4.1 (TEMP BED) | used |
| 30 | PA5 | `/CPU/PA5_THERM-2` | ADC1_IN5, board temperature (TH1). Not 5 V tolerant | TH1, on board | used |
| 31 | PA6 | `/CPU/PA6_THERM-PINDA` | ADC1_IN6 `pinda_T`: sampled, value never used | J7.1 (ZMIN) | **FREE** (analog) |
| 32 | PA7 | `/ETHERNET/ETH_RMII_CRS_DV` | ETH CRS_DV | U1 (Ethernet PHY) | used |
| 33 | PC4 | `/ETHERNET/ETH_RMII_RXD0` | ETH RXD0 | U1 (Ethernet PHY) | used |
| 34 | PC5 | `/ETHERNET/ETH_RMII_RXD1` | ETH RXD1 | U1 (Ethernet PHY) | used |
| 35 | PB0 | `/LEVEL_CONVERTER/BED-HEAT` | TIM3_CH3, bed heater | P6.1 (HEAT BED) via U5, Q4 | used |
| 36 | PB1 | `/LEVEL_CONVERTER/HEAT-0` | TIM3_CH4, nozzle heater | P5.1 (HEATER) via U5, Q3 | used |
| 37 | PB2 | `Net-(R80-Pad2)` | not configured. BOOT1 strap, 4k7 to GND | R80 pad only | routed, ignored by the firmware |
| 38 | PE7 | `Net-(U10-Pad38)` | nothing | leg of U10 only, [see below](#battlefield-pins) | unused, NOT ROUTED |
| 39 | PE8 | `/ETHERNET/EPHY_RST` | not configured: the PHY reset line is never driven | U1.15 (Ethernet PHY) | routed, ignored by the firmware |
| 40 | PE9 | `/LEVEL_CONVERTER/FAN-1` | `fanHeatBreakPwm`, software PWM | P2.1 (FAN HEATER) via U5, Q2 | used |
| 41 | PE10 | `/FANS/FAN-0-TACH` | `fanPrintTach` | P1.3 (FAN MODEL) | used |
| 42 | PE11 | `/LEVEL_CONVERTER/FAN-0` | `fanPrintPwm`, software PWM | P1.1 (FAN MODEL) via U5, Q1 | used |
| 43 | PE12 | `/PERIPHERALS/LCD-SW1` | `jogWheelENC`, knob button | J8.3 (LCD) | used |
| 44 | PE13 | `/PERIPHERALS/LCD-SW3` | `jogWheelEN2`, knob | J8.7 (LCD) | used |
| 45 | PE14 | `/FANS/FAN-1-TACH` | `fanHeatBreakTach` | P2.3 (FAN HEATER) | used |
| 46 | PE15 | `/PERIPHERALS/LCD-SW2` | `jogWheelEN1`, knob | J8.5 (LCD) | used |
| 47 | PB10 | `/CPU/PB10_SCK2` | SPI2_SCK, display | J8.8 (LCD) | used |
| 48 | PB11 | `/ETHERNET/ETH_RMII_TX_EN` | ETH TX_EN | U1 (Ethernet PHY) | used |
| 49 | VCAP1 | `Net-(C106-Pad1)` | core regulator capacitor | - | power |
| 50 | VDD | `+3V3` | supply | - | power |
| 51 | PB12 | `/ETHERNET/ETH_RMII_TXD0` | ETH TXD0 | U1 (Ethernet PHY) | used |
| 52 | PB13 | `/ETHERNET/ETH_RMII_TXD1` | ETH TXD1 | U1 (Ethernet PHY) | used |
| 53 | PB14 | `USB-HS_N` | USB host D- | J20.2 (USB-A) | used |
| 54 | PB15 | `USB-HS_P` | USB host D+ | J20.3 (USB-A) | used |
| 55 | PD8 | `/Trinamic driver/E-DIR` | `e0Dir` | U8 (driver Y) | used |
| 56 | PD9 | `/Trinamic driver/E-Step` | `e0Step` | U8 (driver Y) | used |
| 57 | PD10 | `/Trinamic driver/E-EN` | `e0Enable` | U8 (driver Y) | used |
| 58 | PD11 | `/PERIPHERALS/LCD-RS` | `displayRs` | J8.6 (LCD) | used |
| 59 | PD12 | `/CPU/PD12_Y-DIR` | `yDir` | U9 (driver E) | used |
| 60 | PD13 | `/CPU/PD13_Y-STEP` | `yStep` | U9 (driver E) | used |
| 61 | PD14 | `/CPU/PD14_Y-EN` | `yEnable` | U9 (driver E) | used |
| 62 | PD15 | `/CPU/PD15_Z-DIR` | `zDir` | U6 (driver Z) | used |
| 63 | PC6 | `/PERIPHERALS/ESP-Rx` | USART6_TX, ESP | J10.1 (ESP Wi-Fi) | used |
| 64 | PC7 | `/PERIPHERALS/ESP-Tx` | USART6_RX, ESP | J10.8 (ESP Wi-Fi) | used |
| 65 | PC8 | `/PERIPHERALS/LCD-RST` | `displayRst` | J8.4 (LCD) | used |
| 66 | PC9 | `/PERIPHERALS/LCD-CS` | `displayCs` | J8.2 (LCD) | used |
| 67 | PA8 | `/CPU/PA8_Z-MIN` | `zMin`, Z probe, EXTI8 | J7.2 (ZMIN) | used |
| 68 | PA9 | `/CPU/PA9_USB-FS-VBUS` | `fsVBUSSens`: set to input, never read | J2.1 (micro USB) via 2k/1k | routed, ignored by the firmware |
| 69 | PA10 | `/CPU/PA10_USB-FS-ID` | not configured (USB ID) | J2.4 (micro USB) via 1k + ferrite | **FREE** (awkward) |
| 70 | PA11 | `USB-FS_N` | USB device D- | J2.2 (micro USB) | used |
| 71 | PA12 | `USB-FS_P` | USB device D+ | J2.3 (micro USB) | used |
| 72 | PA13 | `/CPU/SWDIO` | SWDIO | J21.3 (SWD), GND via appendix | debug |
| 73 | VCAP2 | `Net-(C107-Pad1)` | core regulator capacitor | - | power |
| 74 | VSS | `GND` | ground | - | power |
| 75 | VDD | `+3V3` | supply | - | power |
| 76 | PA14 | `/CPU/SWCLK` | SWCLK | J21.1 (SWD) | debug |
| 77 | PA15 | `/Trinamic driver/E-Diag` | `e0Diag` | U8 (driver Y) only | used |
| 78 | PC10 | `/CPU/PC10_SCK` | SPI3_SCK, flash U2 | on board | used |
| 79 | PC11 | `/FLASH/MISO` | SPI3_MISO, flash U2 | on board | used |
| 80 | PC12 | `/FLASH/MOSI` | SPI3_MOSI, flash U2 | on board | used |
| 81 | PD0 | `/CPU/PD0_X-DIR` | `xDir` | U7 (driver X) | used |
| 82 | PD1 | `/CPU/PD1_X-STEP` | `xStep` | U7 (driver X) | used |
| 83 | PD2 | `/CPU/PD2_Z-EN` | `zEnable` | U6 (driver Z) | used |
| 84 | PD3 | `/CPU/PD3_X-EN` | `xEnable` | U7 (driver X) | used |
| 85 | PD4 | `/CPU/PD4_Z-STEP` | `zStep` | U6 (driver Z) | used |
| 86 | PD5 | `Net-(R64-Pad2)` | USART2 half duplex, open drain, TMC2209 bus, via R64 1k | U6 to U9 (all four drivers) | used |
| 87 | PD6 | `/Trinamic driver/MOT-UART` | not configured ("no longer used"), sits on the TMC bus | U6 to U9 (all four drivers) | routed, ignored by the firmware |
| 88 | PD7 | `/FLASH/FLASH-CSN` | `extFlashCs` | U2 (8 MB flash) | used |
| 89 | PB3 | `/CPU/SWO` | not configured (SWO trace pin) | J21.5 (SWD) | **FREE** |
| 90 | PB4 | `/PERIPHERALS/FILAMENT_SENSOR` | `fSensor`, filament sensor | J9.2 (FILAMENT SENSOR) | used |
| 91 | PB5 | `/CPU/PB5` | `WP2_Pin`: floating input, never read | J23.2 (free I/O) | **FREE** |
| 92 | PB6 | `/CPU/TX_1` | nothing starts USART1 | J23.3 (free I/O) | **FREE** |
| 93 | PB7 | `/CPU/RX_1` | nothing starts USART1 | J23.4 (free I/O) | **FREE** |
| 94 | BOOT0 | `/CPU/BOOT0` | boot strap | J1.2 (BOOT 0) via 4k7, GND via appendix | strap |
| 95 | PB8 | `/CPU/PB8_SCL` | I2C1_SCL, config EEPROM | J23.5 (free I/O) | used, keep off |
| 96 | PB9 | `/CPU/PB9_SDA` | I2C1_SDA, config EEPROM | J23.6 (free I/O) | used, keep off |
| 97 | PE0 | `/CPU/PE0` | `WP1_Pin`: floating input, never read | J23.1 (free I/O) | **FREE** |
| 98 | PE1 | `/CPU/PE1_Y-Diag` | `yDiag`, EXTI1 | U9 (driver E) only | used |
| 99 | VSS | `GND` | ground | - | power |
| 100 | VDD | `+3V3` | supply | - | power |

### Battlefield pins

PC14, PC15 and PE7 have no copper, but they have a leg. In need, in the field, with a microscope and a steady hand (so before the first beer, not
after), a thin enamelled wire goes on the leg of U10. LQFP100, 0.5 mm pitch, count from the dot at pin 1. Glue the wire down right away, the leg
is weaker than your ambitions.

| Pin | Leg | Input, interrupt | Output | Special functions | Watch out |
|---|---|---|---|---|---|
| **PE7** | 38 | yes, EXTI7 | full strength, like J23 | TIM1_ETR, FSMC_D4 [M], useless here | the best of the three. EXTI7 is shared with PB7 (J23.4), only one of them can have the interrupt |
| **PC14** | 8 | yes, EXTI14 | **weak**: sinks 3 mA at most, up to 2 MHz, 30 pF [D] | OSC32_IN, 32.768 kHz crystal for a clock that survives power-off | it can pull a wire to GND, it must not feed anything: a LED between the pin and GND is forbidden [D] |
| **PC15** | 9 | yes, EXTI15 | weak, the same limits [D] | OSC32_OUT | EXTI15 collides with PA15, the diagnostics of the E motor, if that ever gets an interrupt |

- None of them has an ADC, a UART, SPI, I2C or PWM. Slow software protocols work: a button, a DHT sensor, a transistor, a bit-banged bus.
- PC14 and PC15 are neighbours on legs 8 and 9, so one slip makes them one pin.
- PC14 + PC15 with a crystal and VBAT would give a real-time clock. VBAT is tied to +3V3 on this board, so it dies with the power anyway.

Easier victims than a chip leg, because a pad or a part is there: **PB2** (pad of R80, 4k7 to GND, it is BOOT1), **PE4** (LED D17 `USB OVER.`).

**Timers on the MINI**

| Timer | Used for | Free? |
|---|---|---|
| TIM1 | initialised, but its outputs are connected to no pin | practically yes |
| TIM2 | buzzer | no |
| TIM3 | bed (CH3) and nozzle (CH4) heater, 84 MHz / 16384 / 256 = 20 Hz | time base no, CH1 and CH2 yes |
| TIM4, TIM8 to TIM11, TIM13 | nothing | yes |
| TIM5, TIM6, TIM7, TIM12, TIM14 | system tick, moves, temperature, steppers, 1 kHz tick (fans, knob, sound) | no |

## 5. Power

Twenty-four volts come in and everything else is cooked from them. Treat them like the Prýgl in November:
looks calm, but you do not want to fall in.

| Rail | Source | Regulator, fuse | Where you can tap it |
|---|---|---|---|
| Raw 24 V `Net-(J4-Pad1)` | PSU via J6.2, J6.4 | **no fuse** | J4 (before the power switch) |
| `+24V` | J4 through the external switch to J5 | **no fuse** | J5 |
| `24V2` | `+24V` | F1, 7.5 A | P5.2, P6.2 |
| `+24VMOT` | `+24V` via ferrite L12 (6 A) | F3, 3 A; TVS D18 SMAJ28A; 330 uF + 4 x 100 uF | no connector |
| `+5V` | `+24VMOT` | U3 LM25011 buck, 2.51 V x (1 + 10k/10k) = 5.0 V | J7.4, J9.1, J8.1, P1.2, P2.2 (each via a 3 A ferrite), JP1.2 |
| USB-A VBUS | `+5V` | U12 STMPS2141, 500 mA switch [D] | J20.1, switched by PE5 |
| `+3V3` | `+5V` | U4 NCP1117-3.3 linear | J23.7, J23.8 (via ferrite L11), J1.1, J10.2, J10.6 |
| VDDA, VREF+ | `+3V3` via ferrite L47 | - | no connector |
| Micro-USB 5 V | your PC | isolated by the open JP1 | J2.1. Do not mix with `+5V` |
| GND | - | - | J23.9, J23.10, J10.7, J21.2, J1.3, J8.11, J8.13, mounting holes J16 to J19 |

**Budget, thinnest part first**

| Rail | What limits it | Plan with |
|---|---|---|
| 24 V, whole printer | PSU 24 V / 150 W [D] = 6.25 A. The sum of F1 and F3 is higher, so the fuses do not protect the PSU | what is left after bed and nozzle. While heating: almost nothing |
| 24 V at P5.2 / P6.2 | F1 7.5 A, shared by both heaters | own fuse for your load |
| 24 V at J4 / J5 | **nothing on the board** | own fuse within a few centimetres, no exceptions |
| +24VMOT | F3 3 A for four motor drivers and the 5 V converter; no connector carries it | do not tap |
| +5 V | U3 LM25011: 2.0 A average maximum [D], schematic says 5 V / 2 A. It feeds everything below: the 3.3 V regulator, two fans, the display, USB-A | 300 mA in total |
| +3.3 V | U4 NCP1117 burns (5.0 - 3.3) V x I. With 108 C/W [D], 40 C air and 125 C junction [M]: 85 / 108 / 1.7 = 0.46 A for the MCU, Ethernet, Wi-Fi, flash **and you** | 50 mA in total |

The two "plan with" numbers for 5 V and 3.3 V are a cautious engineering choice, not a datasheet value:
nobody has measured the board's own consumption yet ([open point 6](#11-open-points)).
The copper is not the problem: the narrowest trace is 0.3 mm to J7.4 and J9.1, 0.5 mm to J23.7, J8.1, P1.2 and P2.2.

Three more things worth zgómnout:

- 5 V is made from +24VMOT, so a blown **F3** (3 A) takes the motors, 5 V, 3.3 V and the display with it.
- Plugging in micro-USB does not power the board; JP1 is open. The printer needs its 24 V.
- P5 and P6 always carry +24 V on pin 2, heater on or off. The MOSFET switches the **ground** side.

## 6. Switched outputs

You can steal these, but the firmware is a jealous partner and will make a scene.

| Output | Where | Topology and part | Limit | Drive | What the firmware does if you steal it |
|---|---|---|---|---|---|
| Print fan | P1.1, +5 V on P1.2 | low side, Q1 MMBF170 | 0.5 A, 0.3 W (schematic). No flyback diode | PE11, software PWM 20 Hz | no tach: warning 12816, print pauses |
| Hotend fan | P2.1, +5 V on P2.2 | low side, Q2 MMBF170 | 0.5 A, 0.3 W (schematic). No flyback diode | PE9, software PWM, on above 45 C | no tach: warning 12828, hotend off, print pauses |
| Nozzle heater | P5.1, +24 V on P5.2 | low side, Q3 PSMN2R6-40YS, 40 V, flyback D12 3 A | F1 7.5 A shared with the bed | PB1, TIM3_CH4, 20 Hz | red screens 12202, 12204, 12206, 12208 |
| Heated bed | P6.1, +24 V on P6.2 | low side, Q4 PSMN2R6-40YS, 40 V, flyback D14 3 A | F1 7.5 A shared with the nozzle | PB0, TIM3_CH3, 20 Hz | red screens 12201, 12203, 12205, 12207 |
| USB-A power | J20.1 | **high side**, U12 STMPS2141 | 500 mA [D] | PE5, low = on | the USB host cuts it for 200 ms at boot and again after USB errors. No flash drive, no printing from it |
| Buzzer line | J8.14 | push-pull 3.3 V, 100R | a few mA | PA0, TIM2_CH1, 50 % duty at full volume | nothing, it just beeps |
| Display lines | J8.2, .4, .6, .8, .10 | push-pull 3.3 V, 100R to 510R | a few mA | PC9, PC8, PD11, SPI2 | no display, no menu |
| ESP lines | J10.1, .3, .4 | push-pull 3.3 V, direct | a few mA, J10.4 3 mA | PC6, PE6, PC13 | no Wi-Fi, Ethernet keeps working |

- Error numbers come from `lib/Prusa-Error-Codes/yaml/buddy-error-codes.yaml`; 12 is the MINI prefix.
- **Fan outputs are 5 V, not 24 V.** The PWM is made in software from the 1 kHz tick: 50 steps, 20 Hz, print
  fan never below 20 % duty (`CFanCtlCommonConsts.hpp`), below 40 % the pulse position is random on purpose.
  A LED on it looks like a disco in Líšeň.
- A fan output starts with full power until it sees 4 tach edges or 2 s pass (`CFanCtl3Wire.cpp`).
- `Fan Check` can be switched off in the menu (`fan_check_enabled`). The printer then does not notice a dead fan.
- On a crash or red screen `hwio_safe_state()` sets **both fans to full**, heaters and motors off. J23 is left alone.
- Q3 and Q4 are gated through U5 (AHCT125) from 5 V, 100k gate pull-down: heaters stay off while the MCU is in reset.

**Which G-code can switch a pin in 9.2.0?** None. `M42`, `M43`, `M226`, `M280`, `M380` and `M381` are not in the
source; `M260`, `M261` and `M262` to `M268` are compiled only for boards with an I2C expander, `M150` only for printers
with LEDs, `M355` is dead code. `M400` exists and only waits for moves to finish.
What stock G-code can move on this board:

| G-code | Output | Use |
|---|---|---|
| `M106 S0..255`, `M107` | P1.1 | 5 V load, 0.3 A or less (5 V budget; Q1 alone stands 0.5 A), 20 Hz PWM, no tach means warning 12816 |
| `M300 S<Hz> P<ms> V<0..1>` | J8.14 | a tone of up to 65 kHz and 5 s: can trigger an optocoupler or a tone detector |
| `M104`, `M140` | P5, P6 | heater control loop only, never a plain switch |

## 7. Analog inputs

Five channels. Two of them only hang there, like the Brno dragon under the ceiling of the old town hall.

ADC1, 12 bit, 3.3 V reference (VREF+ = VDDA = +3V3 behind ferrite L47), circular DMA (`peripherals.cpp`, `adc.hpp`).

| Channel | MCU pin | Where | Circuit | Full scale at the source | Filter corner | Used by 9.2.0 |
|---|---|---|---|---|---|---|
| IN10 | PC0 | P3.1, nozzle thermistor | 4k7 to 3.3 V, 2 x 2k37, clamp | 3.3 V | 336 Hz | yes, safety |
| IN4 | PA4 | P4.1, bed thermistor | 4k7 to 3.3 V, 2 x 2k37, clamp | 3.3 V | 336 Hz | yes, safety |
| IN6 | PA6 | **J7.1, free** | 4k7 to 3.3 V, 2 x 1k8, clamp | 3.3 V | 442 Hz | sampled, ignored |
| IN5 | PA5 | TH1 on the board, no connector | 4k7 to 3.3 V, 100k NTC to GND | 3.3 V | none | yes, board temperature |
| IN3 | PA3 | rail `24V2` behind F1 | 10k / 1k divider, 24 V reads 2.18 V | 36.3 V | 1.75 kHz | sampled, ignored |
| TEMPSENSOR, VREFINT | internal | inside the MCU | - | - | - | yes, MCU temperature |

- The three connector inputs have a **4k7 pull-up to 3.3 V right at the pin**. A thermistor goes from the pin to GND and
  that is all; a voltage source must be much stronger than 4k7 and stay within 0 to 3.3 V.
- For J7.1 take GND from J7.3. `AdcGet::pinda()` already returns the value (10 bit), it only needs a caller.
- **PA4 and PA5 are 3.3 V only.** P4.1 is protected by 2k37 and a clamp, PA5 by nothing.
- P3 and P4 belong to the heater safety. Disturb them and you get MINTEMP, MAXTEMP or thermal runaway, and rightly so.

## 8. The NFC chip

U11 is an **ST25DV64K**: an 8 KB EEPROM with I2C on one side and an NFC (ISO 15693, Type 5 [M]) antenna on the other.
In the MINI it only keeps the settings. The NFC half sits there like a Porsche used to fetch rohlíky.

**Wiring**

| U11 pin | Name | Goes to |
|---|---|---|
| 1 | V_EH, energy harvesting output (`VOUT` in the schematic) | **not connected**, no copper |
| 2, 3 | AC0, AC1, antenna coil | J11 shell, J11 centre; C49 10p* across |
| 4 | GND | GND |
| 5, 6 | SDA, SCL | PB9, PB8, J23.6, J23.5; 1k5 pull-ups R29, R28 |
| 7 | GPO, interrupt output | **not connected**, no copper |
| 8 | VCC | +3V3 |

- There is no LPD pin: LPD and VDCG exist only in the 10-ball and 12-pin packages [D].
- I2C addresses (`st25dv64k_internal.h`, 8-bit form): **0xA6 / 0xA7** user memory and dynamic registers,
  **0xAE / 0xAF** system configuration. In 7-bit form 0x53 and 0x57. Bus speed 400 kHz.
- The MINI is sold without an antenna: `nfc.cpp` says so and returns `false` for `PrinterModel::mini`.

**What is stored where** (`st25dv64k.cpp`, `backend_instance.hpp`)

| Address | Content | From the NFC side |
|---|---|---|
| 0x0000 to 0x04FF | area 1, 1280 B. **Not used by 9.2.0 on the MINI** | read and write without a password, set again at every boot |
| 0x0500 to 0x124F | config store, bank 1 | firmware comment: "RF N/A" (register value `0b1101`) |
| 0x1250 to 0x1F9F | config store, bank 2 | same |
| 0x1FA0 to 0x1FFF | 96 B left over | same |

The config store holds calibration and, in plain form, the **Wi-Fi password, the PrusaLink password and the Connect token**
(`store_definition.hpp`).

**What works today and what does not**

| Wish | Reality in 9.2.0 on the MINI |
|---|---|
| Read the chip with a phone | yes, once you fit a coil on J11. Without a coil there is nothing to talk to |
| Phone opens a web page when it touches the printer | yes: write a normal NDEF URL record into area 1 with the phone. A **factory reset erases it**: it fills the whole chip, all 8192 B, with 0xFF. Firmware 4.4.1 erased only the first 2 KB |
| Send Wi-Fi credentials over NFC | **no.** The code exists (`nfc.cpp`) but `HAS_NFC` is off for the MINI, it is on only for MK3.5, MK4 and Core One |
| Energy harvesting | not without soldering to pin 1 of a 0.65 mm pitch chip. Expect milliamps: ST measured about 3 V at 0.7 to 2.7 mA [D] |
| Own firmware reads what the phone wrote | easy: `st25dv64k_user_read_bytes(0, ...)` |

### Reading spools (OpenPrintTag)

**The chip on the board cannot do it.** U11 is a *tag*, like the sticker on the spool. Two stickers have nothing to say to each other; one side has to be a *reader*.
The Core One uses a separate board with its own processor for that (`HAS_ANFC` in the firmware), the MINI has neither the board nor the flash for its screens.

OpenPrintTag is NFC-V, ISO 15693, designed around the ICODE SLIX2 chip [D]. The reader has to speak that:

| Reader | ISO 15693 | Connects by |
|---|---|---|
| PN5180 module | yes [D] | SPI |
| ST25R3916 | yes [D] | SPI |
| PN532, the cheap red one | **no** [D] | - |
| phone | most of them | - |

Three ways to do it on a MINI, from the least hokna:

| # | How | What it needs |
|---|---|---|
| 1 | Phone reads the spool, you pick the filament on the printer | nothing |
| 2 | **Reader + small computer (Raspberry Pi, ESP32-S3 as USB host) on the micro-USB, J2.** It reads the tag and sends `M865 S"PETG" L2`: slot 3 now holds PETG | no change in the printer firmware, no pin of J23. Slots count from 0 |
| 3 | Reader board on J23.2 (PB5), one-wire serial line to the printer | own code in the printer, about as much work as it sounds |

Way 2 is the one for the MMU: five spools, one reader with five antennas or one antenna where you hold the spool before loading. The printer then stops
asking `Wrong filament type` before a print, because it knows. Not built yet, only read in the source (`M865.cpp`).

**Antenna:** the chip has 28.5 pF inside [D]. Resonance at 13.56 MHz then needs a coil of about
1 / ((2 pi f)^2 C) = 4.8 uH, minus what the coax and C49 add. J11 fits a U.FL plug; its shell is AC0, not GND.

**Safe way to use it**

1. Scan with the printer **switched off**. The phone powers the chip.
2. With the **stock firmware**, do not leave a phone lying on the antenna during a print. RF and I2C share one memory; the chip can refuse
   I2C while it serves RF [M], and after three failed tries in a row the firmware ends with a red screen. A short tap is a matter of milliseconds.
3. Write only below 0x0500.

**So is NFC on the MINI good for nothing?** No. The chip is the same as in the MK4 and Core One, the MINI only has no antenna and the firmware ignores the
radio side. With own firmware the collision is solved in software: keep RF switched off (register `RF_MNGT`), switch it on only when a menu asks for a phone. The
warning above is for people who solder a coil to a stock printer and leave a phone on it overnight.

**Never write** (this is about your own code and I2C, the radio cannot get there)

- any address from 0x0500 up: that is the printer's configuration
- the system configuration (0xAE), above all the area ends `ENDA1` to `ENDA3`, `RFA1SS` to `RFA3SS`, `I2CSS`, `LOCK_CFG`
- the I2C password. The firmware presents the factory one (all zeros) at every boot

**Privacy:** the RF passwords are zeros from the factory [D] and the firmware never sets its own. By the datasheet as we remember it [M],
area 2 can then be **read** by anybody who presents that password. With a coil on the outside of the printer, assume that a stranger
with a phone can read your Wi-Fi password until [open point 5](#11-open-points) proves otherwise.

## 9. Debug and flashing

**The appendix.** Next to J1, between two milled slots and marked `!` on both sides of the board, is a tongue 1.4 mm wide.
Two signals run through it and end on GND: **BOOT0** (inner layer 2, net tie NT3) and **SWDIO** (inner layer 4, net tie NT4).

| Appendix | BOOT0 | SWDIO | Result |
|---|---|---|---|
| intact | shorted to GND | shorted to GND | no DFU, no debugger, whatever you do with J1 |
| broken | set by J1 through 4k7 | free | DFU and SWD work, Prusa's `README.md` requires this for custom firmware |

Breaking it is irreversible. [How to do it](https://help.prusa3d.com/article/flashing-custom-firmware-mini-mini_14), written by Prusa: by itself it does not void the
warranty, but they do not answer for any damage a printer without it does.

In theory, firmware can also be loaded with the appendix intact, by introducing an electromagnetic pulse at the right moment.

**SWD, J21** (silk `CLK GND DIO RST SWO`): there is **no supply pin**. Take the 3.3 V reference for the probe from J1 pin 1.
Power the board from its own 24 V. JTAG is not available, its pins serve the extruder and the filament sensor.
SWO is wired, but `doc/debugging_profiling.md` reports that the trace output does not work.

**BOOT0, J1** (silk on the back `3v3 BOOT GND`)

| Jumper | Boots |
|---|---|
| pins 2-3 (factory position in the PCB file) | Prusa bootloader and firmware |
| pins 1-2, appendix broken | ST ROM bootloader. BOOT1 (PB2) is already held low by R80. USB DFU on J2 [M] |

**WARNING:** a mass erase or a write to address 0x08000000 destroys the Prusa bootloader. Never touch the bootloader, option bytes
or OTP. Normal updates go through a `.bbf` file on the USB drive and need none of this.

**Reset:** button SW1 (1k in series), J21.4, or J8.9, which goes to the button on the display.
**USB:** J2 is a CDC serial port of the running firmware, vendor ID 0x2C99 (`usb_device.cpp`).

## 10. Things you could hang on it

With stock firmware you get `M106` and `M300`, end of story. Everything else needs a custom build, hence a broken appendix.
Making a pin work is an evening of hokna: add an `OutputPin` or `InputPin` line to the BUDDY part of
`PIN_TABLE_BOARD_SPECIFIC` in `hwio_pindef.h` (it is applied after the `WP1_Pin` / `WP2_Pin` init, so it wins) and a G-code in
`src/marlin_stubs/gcode.cpp`.

| # | Idea | Pins | Extra parts | Firmware |
|---|---|---|---|---|
| 1 | **MMU3**, five filaments, why this repository exists | J23.3 TX, .4 RX, .1 reset, .9 GND | 3.3 / 5 V level shifter, 5 V and 24 V for the MMU | USART1 + `uart_for_mmu`, reset on PE0 |
| 2 | Chamber light or any DC load | J23.1 or .2 | logic-level N-MOSFET, 100R gate, 100k pull-down, fuse, own supply | `OutputPin`, new M-code |
| 3 | Relay or solenoid | J23.1 | the same MOSFET **plus flyback diode**; coil supply not from J23 | `OutputPin`, new M-code |
| 4 | Addressable LEDs (WS2812) | J23.2 | 74AHCT1G125 at 5 V, 330R in series, own 5 V supply | SPI1_MOSI + DMA; the encoder already exists in `src/hw/neopixel.hpp` |
| 5 | Servo: nozzle wiper, camera | J23.3 (TIM4_CH1) | servo with its own 5 V supply, common GND | TIM4 at 50 Hz. Excludes the MMU |
| 6 | Chamber thermometer | J7.1 and J7.3 | one 100k NTC, nothing else | call `AdcGet::pinda()`, use the thermistor table of the same NTC |
| 7 | Door switch, second filament sensor | J23.1 | switch to GND, 1k in series, internal pull-up | `InputPin`, or interrupt on EXTI0 |
| 8 | Status feed for an ESP32 or Raspberry Pi | J23.3, .4, .9 | 3.3 V device: two wires with 1k in series | USART1 at any baud rate. Excludes the MMU |
| 9 | CAN tool board | J23.2 RX, .3 TX | 3.3 V CAN transceiver, 120R termination | enable the HAL CAN module, write a driver |
| 10 | Camera trigger for time-lapse | J21.5 (PB3) | optocoupler, 470R | `OutputPin` on PB3, pulse at layer change |
| 11 | Same trigger, stock firmware | J8.14 | optocoupler or tone detector tapped at the display cable | `M300 S1000 P50` in the slicer's layer G-code. It beeps, sorry |
| 12 | Tap the printer with a phone, get PrusaLink | J11 | 13.56 MHz coil with U.FL lead | none, see [section 8](#8-the-nfc-chip) |

Rules for all of them: common GND, no 5 V on J23, a pull resistor on every line that must be safe during reset, a flyback diode on
everything with a coil, and a fuse on everything that takes 24 V. It costs less love than a new board.

## 11. Open points

| # | Not verified | How to check it (printer off and unplugged unless stated) |
|---|---|---|
| 1 | J23 on revisions other than 1.0.0 | J23.9 to J20 shield and J23.7 to J1.1: both near 0 Ohm. J23.1 to .4 to the legs of the processor: 97, 91, 92, 93 |
| 2 | That the `*` parts are missing: R83, C5, C49, C129, R71, R72, R97, X1 | R83: J23.3 to J23.4 must **not** read about 1 kOhm. Others: look for empty pads |
| 3 | What the closed-source bootloader does with J23.1 to J23.4 | printer **on**, 10k from the pin to GND, then to J23.7; the voltage must follow the resistor from power-up to the home screen |
| 4 | State of the appendix | J21.3 to J21.2: 0 Ohm = intact, not 0 Ohm = broken |
| 5 | Whether area 2 of the NFC chip can be read with the zero password | fit a coil, use ST's NFC Tap app, present RF password 1 = zeros, try to **read** above 0x0500. Never write |
| 6 | Own consumption of the 5 V and 3.3 V rails | printer **on**, thermometer on U3 and U4 and voltage at J9.1 and J23.7 while Wi-Fi, fans and a USB drive are busy. Then load in small steps |
| 7 | F1 7.5 A and F3 3 A really fitted | pull them out and read the print |
| 8 | Which plug fits P5 / P6 | footprint is Phoenix MSTB style 5.08 mm, part is TBG-5-PW-2P. Try a plug before ordering ten |
| 9 | J11 shell is AC0 | J11 shell to GND must not read 0 Ohm |
| 10 | STM32 limits marked [M]: 25 mA per pin, DFU over USB | ST datasheet of the STM32F407, table "Current characteristics"; ST application note AN2606 |
| 11 | Whether production boards differ from this file. The firmware knows MINIs with 1 MB flash instead of 8 MB (`w25x.hpp`) | read the marking of U2 |

### Discrepancies

| Topic | Netlist | Firmware 9.2.0 | Verdict |
|---|---|---|---|
| J23.1, J23.2 | PE0, PB5, no function name | named `WP1_Pin`, `WP2_Pin`, set to floating input | free, but not "untouched" |
| PE3 | motor Z diagnostics | `peripherals.cpp` initialises `BED_MON_Pin` (pin 3) on port **E** instead of A, so it hits PE3 | harmless, PE3 is set up again right after |
| TMC bus | PD5 through 1k **and** PD6 | only PD5, half duplex | PD6 hangs on the bus and is not a free pin |
| PHY reset PE8 | wired to the PHY | never driven | the PHY relies on its own power-on reset |
| USB-A fault PE4 | wired, with LED D17 | input, never read | the LED is the only overcurrent warning you get |
| USB 5 V sense PA9 | divider gives 1.67 V | input, never read | probably too low for a safe logic 1 anyway [M] |
| Fan PWM | PE9, PE11 are TIM1 outputs | software PWM; `doc/timers.md` still claims TIM1 | the code wins |
| 24 V monitor PA3, probe thermistor PA6 | wired | sampled, results unused | PA6 is yours |
| Old `mini-hardware.md`, 5 V points | lists J9.1, J7.4, USB-A, JP1 | - | incomplete: also J8.1, P1.2, P2.2 |
| Old `mini-hardware.md`, SWD and BOOT0 | pinout correct | - | does not say that both are shorted to GND by the appendix |
| Old `mini-hardware.md`, the rest of J23, J1, J4 to J6, J9, J21, U11 | confirmed | confirmed | no wrong pin found |

### How this was checked

- `BUDDY_v1.0.0.net` was parsed twice, by the skill's converter and by an independent parser, and compared with the copper pads in the
  `.kicad_pcb`: 1075 pins, 0 differences. The rendered schematic sheets were read as a third view.
- MCU pin names were compared between the KiCad symbol and the pin map of `conn_pins.py`: 100 of 100 match.
- Every firmware claim was read in the 9.2.0 source.
- A script re-read this finished file and compared it with the netlist: 25 connectors, 115 pins, 100 MCU rows.

### Sources

- History: tags v4.0.x to v6.3.0 and the initial commit `b57b2abc3` of Prusa-Firmware-Buddy
- Board: [Buddy-board-MINI-PCB](https://github.com/prusa3d/Buddy-board-MINI-PCB), rev.1.0.0, CC BY-SA 4.0. Firmware: [Prusa-Firmware-Buddy](https://github.com/prusa3d/Prusa-Firmware-Buddy), tag v9.2.0
- J23: [Molex 55932-1010](https://www.molex.com/en-us/products/part-detail/559321010), [MicroClasp datasheet](https://www.molex.com/content/dam/molex/molex-dot-com/en_us/pdf/datasheets/987651-6111.pdf). SL header: [Molex 70543-0003](https://www.molex.com/en-us/products/part-detail/705430003)
- FT pins of the STM32F407: [ST community, maximum voltage](https://community.st.com/stm32-mcus-products-25/stm32f407-mcu-maximum-voltage-input-135643), [positive injection](https://community.st.com/stm32-mcus-products-25/positive-injection-on-ft-pin-of-unpowered-device-35935), [datasheet](https://www.cse.chalmers.se/edu/resources/mop/documents/STM32F407-Datasheet.pdf)
- ST25DV64K: [datasheet](https://www.st.com/resource/en/datasheet/st25dv64k.pdf?download=true), [default passwords](https://community.st.com/st25-nfc-rfid-tags-and-readers-54/st25dv-i2c-rf-access-rights-and-passwords-169278), [energy harvesting, AN4913](https://www.st.com.cn/resource/zh/application_note/an4913-energy-harvesting-delivery-impact-on-st25dvi2c-series-behaviour-during-rf-communication-stmicroelectronics.pdf)
- PC14, PC15: [STM32F407 datasheet, copy at Chalmers](https://www.cse.chalmers.se/edu/resources/mop/documents/STM32F407-Datasheet.pdf), [ST community, power switch](https://community.st.com/stm32-mcus-boards-and-hardware-tools-26/don-t-drive-leds-from-these-pins-pc13-pc14-and-pc15-are-supplied-through-the-power-switch-what-does-this-power-switch-really-do-32500)
- OpenPrintTag: [chip, Prusa forum](https://forum.prusa3d.com/forum/openprinttag/nfc-chip-in-prusa-openprinttag); readers: [PN5180, NXP](https://nxp.com/products/PN5180), [comparison with PN532 and ST25R3916, Elechouse](https://www.elechouse.com/docs/pn5180/)
- Power: [LM25011](https://www.ti.com/product/LM25011), [NCP1117](https://www.mouser.com/pdfDocs/NCP1117-D.pdf), [STMPS2141](https://www.st.com/en/switches-and-multiplexers/stmps2141.html), [Prusa PSU 24 V 150 W](https://www.prusa3d.com/en/product/external-psu-24v-150w)
