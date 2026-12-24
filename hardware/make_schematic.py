#!/usr/bin/env python3
"""Writes the schematic of Převaděč spojitosti, the adapter MINI <-> MMU3 (KiCad 7), and checks its netlist.

usage: make_schematic.py [output directory]     (needs KiCad 7 with its symbol libraries)
"""
import csv
import os
import subprocess
import sys

from kisch import Sheet, children, parse

NAME = 'prevadec_spojitosti'
R0603, C0603 = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'
SMA, SMB = 'Diode_SMD:D_SMA', 'Diode_SMD:D_SMB'

s = Sheet(NAME, 'Převaděč spojitosti: Buddy J23 to MMU3', 'A', '2026-12-24',
          ('Level shifter, 24 V input and 5 V supply for the MMU3 on the Original Prusa MINI',
           'Untested on real hardware. Read hardware/README.md before powering anything up.',
           'https://github.com/davidkerny/MINI_MMU'))

# LCSC number -> what it is. Value, package and stock checked at LCSC on 2026-12-23
PARTS = {
    'C12624': 'KENTO KT-0603G',
    'C14663': 'YAGEO CC0603KRX7R9BB104',
    'C21190': 'UNI-ROYAL 0603WAF1001T5E',
    'C2286': 'KENTO KT-0603R',
    'C22452': 'MDD SS54',
    'C22775': 'UNI-ROYAL 0603WAF1000T5E',
    'C23138': 'UNI-ROYAL 0603WAF3300T5E',
    'C25804': 'UNI-ROYAL 0603WAF1002T5E',
    'C4190': 'UNI-ROYAL 0603WAF2201T5E',
    'C474952': 'Cixi Kefa KF128-5.08-2P-AA',
    'C5174473': 'YJYCOIN YNR1050-680M',
    'C61063': 'XLSEMI XL1509-5.0E1',
    'C123820': 'MDD SMBJ26A',
    'C144400': 'JST B10B-XH-A(LF)(SN)',
    'C151394': 'Diodes 74LVC1G17W5-7',
    'C155176': 'TI SN74AHCT125DR',
    'C381116': 'XKB DC-005-5A-2.0',
    'C960026': 'BHFUSE BSMD1812-200-30V',
    'C2843277': 'Rubycon 50TZV100M8X10.5',
}


def part(lcsc):
    return {'LCSC': lcsc, 'MPN': PARTS[lcsc]}


def resistor(ref, value, x, y, lcsc, horizontal=True):
    s.place('Device:R', ref, value, x, y, 90 if horizontal else 0, footprint=R0603, **part(lcsc),
            ref_at=(0, -2.286) if horizontal else (1.778, -1.016), value_at=(0, 2.286) if horizontal else (1.778, 1.016),
            justify='center' if horizontal else 'left')


def capacitor(ref, value, x, y, lcsc, footprint=C0603, polarized=False):
    s.place('Device:C_Polarized' if polarized else 'Device:C', ref, value, x, y, footprint=footprint, **part(lcsc),
            ref_at=(2.794, -1.27), value_at=(2.794, 1.27))


def stub(ref, pin, net, length=5.08, left=False):
    """Short wire with a net name"""
    x, y = s.pin(ref, pin)
    end = (round(x + (-length if left else length), 4), y)
    s.wire((x, y), end)
    s.label(net, end, 180 if left else 0)


def ground(ref, pin, dx=0.0, dy=0.0):
    x, y = s.pin(ref, pin)
    s.wire((x, y), (x + dx, y), (x + dx, y + dy))
    s.power('GND', (x + dx, y + dy))


# --- Buddy board -------------------------------------------------------------------------------------------------
s.box(12.7, 15.24, 92.71, 115.57)
s.text('1  PRINTER: Buddy board J23, cable 1:1', (14, 16.6), 1.8, True)
s.place('Connector_Generic:Conn_01x10', 'J1', 'BUDDY J23', 53.34, 38.1, footprint='Connector_JST:JST_XH_B10B-XH-A_1x10_P2.50mm_Vertical',
        ref_at=(2.54, -1.27), value_at=(2.54, 1.27), **part('C144400'))
for pin, net in ((1, 'RESET_3V3'), (2, 'LED_3V3'), (3, 'TX_3V3'), (4, 'RX_3V3'), (7, '+3V3_BUDDY')):
    stub('J1', pin, net, 7.62, True)
s.no_connect(s.pin('J1', 5), s.pin('J1', 6))
x, y = s.pin('J1', 8)
s.wire((x, y), (x - 2.54, y), (x - 2.54, y - 2.54))
s.junction((x - 2.54, y - 2.54))
x, y = s.pin('J1', 10)
s.wire(s.pin('J1', 9), (x - 2.54, y - 2.54), (x - 2.54, y))
s.wire((x, y), (x - 2.54, y), (x - 2.54, y + 1.27))
s.junction((x - 2.54, y))
s.power('GND', (x - 2.54, y + 1.27))
s.text('JST XH 2.5 mm here, Molex MicroClasp 51382-1000 (2.0 mm) at the Buddy end.\n'
       'Pins 5 and 6 are the I2C bus of the printer EEPROM. NEVER connect them.\n'
       'Pins 7 and 8 are one 3.3 V output, 50 mA at most. The adapter takes about 2 mA.\n'
       'R83 on the Buddy board (between pins 3 and 4) must not be fitted.', (14, 60.96), 1.1)
resistor('R1', '10k', 22.86, 82.55, 'C25804', False)
resistor('R2', '10k', 45.72, 82.55, 'C25804', False)
resistor('R10', '10k', 68.58, 82.55, 'C25804', False)
for ref, net in (('R1', 'RESET_3V3'), ('R2', 'TX_3V3'), ('R10', 'GND')):
    x, y = s.pin(ref, 1)
    s.wire((x, y), (x, y - 1.27))
    s.label('LED_3V3' if ref == 'R10' else '+3V3_BUDDY', (x, y - 1.27), 0)
    x, y = s.pin(ref, 2)
    s.wire((x, y), (x, y + 2.54))
    s.power('GND', (x, y + 2.54)) if net == 'GND' else s.label(net, (x, y + 2.54), 0)
s.place('Device:LED', 'D4', 'red', 50.8, 105.41, 180, footprint='LED_SMD:LED_0603_1608Metric', **part('C2286'),
        ref_at=(-1.27, -3.302), value_at=(0, 3.048), justify='center')
resistor('R9', '1k', 36.83, 105.41, 'C21190')
s.wire(s.pin('R9', 2), s.pin('D4', 2))
s.text('printer on', (62.23, 104.6), 1.1)
stub('R9', 1, '+3V3_BUDDY', 2.54, True)
ground('D4', 1, 2.54, 1.27)

# --- Level shifter -----------------------------------------------------------------------------------------------
s.box(95.25, 15.24, 189.23, 115.57)
s.text('2  LEVEL SHIFTER: either side may be without power', (96.5, 16.6), 1.8, True)
AHCT = dict(footprint='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm', **part('C155176'))
for unit, y, source, resistor_ref, out in ((1, 30.48, 'TX_3V3', 'R3', 'MMU_RX'), (2, 52.07, 'RESET_3V3', 'R4', 'MMU_RESET')):
    s.place('74xx:74LS125', 'U1', '74AHCT125', 127, y, unit=unit, ref_at=(-2.54, -7.62), value_at=(-2.54, -5.334), **AHCT)
    oe, i, o = {1: (1, 2, 3), 2: (4, 5, 6)}[unit]
    stub('U1', i, source, 5.08, True)
    resistor(resistor_ref, '100R', 149.86, y, 'C22775')
    s.wire(s.pin('U1', o), s.pin(resistor_ref, 1))
    stub(resistor_ref, 2, out, 5.08)
    ground('U1', oe)
for unit, x, (oe, i, o) in ((4, 113.03, (13, 12, 11)),):
    s.place('74xx:74LS125', 'U1', '74AHCT125', x, 95.25, unit=unit, ref_at=(-2.54, -7.62), value_at=(-2.54, -5.334), **AHCT)
    ground('U1', i, 0, 5.08)
    s.no_connect(s.pin('U1', o))
    x0, y0 = s.pin('U1', oe)
    s.wire((x0, y0), (x0, y0 + 5.08))
    s.power('+5V', (x0, y0 + 5.08), 180)
s.text('unused gate', (120.65, 97.79), 1.1)
s.place('74xx:74LS125', 'U1', '74AHCT125', 154.94, 95.25, unit=5, ref_at=(-17.78, -1.27), value_at=(-17.78, 1.016), **AHCT)
s.power('+5V', s.pin('U1', 14))
s.power('GND', s.pin('U1', 7))
capacitor('C6', '100n 50V', 167.64, 95.25, 'C14663')
s.wire(s.pin('C6', 1), (167.64, s.pin('U1', 14)[1]), s.pin('U1', 14))
s.wire(s.pin('C6', 2), (167.64, s.pin('U1', 7)[1]), s.pin('U1', 7))

s.place('74xGxx:74LVC1G17', 'U2', '74LVC1G17', 129.54, 71.12, 180, footprint='Package_TO_SOT_SMD:SOT-23-5', **part('C151394'),
        ref_at=(-10.16, -8.89), value_at=(-10.16, -6.604))
s.no_connect(s.pin('U2', 1))
resistor('R5', '330R', 111.76, 71.12, 'C23138')
s.wire(s.pin('R5', 2), s.pin('U2', 4))
stub('R5', 1, 'RX_3V3', 2.54, True)
resistor('R6', '1k', 151.13, 71.12, 'C21190')
s.wire(s.pin('U2', 2), s.pin('R6', 1))
stub('R6', 2, 'MMU_TX', 12.7)
resistor('R7', '10k', 160.02, 64.77, 'C25804', False)
s.wire(s.pin('R7', 2), (160.02, 71.12))
s.junction((160.02, 71.12))
s.power('+5V', s.pin('R7', 1))
x, y = s.pin('U2', 3)
s.wire((x, y), (x + 3.81, y))
s.power('GND', (x + 3.81, y), 90)
x, y = s.pin('U2', 5)
s.wire((x, y), (x, y + 1.27), (x + 5.08, y + 1.27))
s.label('+3V3_BUDDY', (x + 5.08, y + 1.27), 0)
capacitor('C7', '100n 50V', 175.26, 80.01, 'C14663')
x, y = s.pin('C7', 1)
s.wire((x, y), (x - 2.54, y))
s.label('+3V3_BUDDY', (x - 2.54, y), 180)
s.power('GND', s.pin('C7', 2))

# --- MMU ---------------------------------------------------------------------------------------------------------
s.box(191.77, 15.24, 284.48, 115.57)
s.text('3  MMU3: use the MK4 cable OR the MK3 cable', (193, 16.6), 1.8, True)
s.place('Connector_Generic:Conn_02x06_Odd_Even', 'J5', 'MMU, MK4 cable', 233.68, 36.83, footprint='MINI_MMU:Molex_CLIK-Mate_503154-1290',
        ref_at=(-1.27, -10.16), value_at=(-1.27, -7.874), MPN='Molex 503154-1290', LCSC='')
s.text('Molex CLIK-Mate 503154-1290, standing. The same connector and pinout as J6 (MMU) of the xBuddy.\nPins 2, 4 (RS485) and 8 (AC fault) are not used by the MMU3.', (193, 54.61), 1.1)
stub('J5', 1, 'MMU_RX', 7.62, True)
stub('J5', 3, 'MMU_TX', 7.62, True)
s.no_connect(s.pin('J5', 2), s.pin('J5', 4), s.pin('J5', 8))
stub('J5', 6, 'MMU_RESET')
x, y = s.pin('J5', 5)
s.wire((x, y), (x - 22.86, y))
s.power('+5V', (x - 22.86, y))
x7, y7 = s.pin('J5', 7)
x11, y11 = s.pin('J5', 11)
s.wire((x7, y7), (x7 - 2.54, y7), (x7 - 2.54, y11), (x7 - 2.54, y11 + 1.27))
s.wire(s.pin('J5', 9), (x7 - 2.54, s.pin('J5', 9)[1]))
s.wire((x11, y11), (x7 - 2.54, y11))
s.junction((x7 - 2.54, s.pin('J5', 9)[1]), (x7 - 2.54, y11))
s.power('GND', (x7 - 2.54, y11 + 1.27))
x, y = s.pin('J5', 10)
x12, y12 = s.pin('J5', 12)
s.wire((x, y), (x + 20.32, y), (x + 20.32, y - 3.81))
s.wire((x12, y12), (x12 + 20.32, y12), (x12 + 20.32, y))
s.junction((x + 20.32, y))
s.power('+24V', (x + 20.32, y - 3.81))
s.place('Connector_Generic:Conn_01x05', 'J3', 'MMU signals, MK3 cable', 233.68, 71.12, footprint='Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical',
        LCSC='', MPN='pin header 1x5 2.54 mm', ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
x, y = s.pin('J3', 1)
s.wire((x, y), (x - 22.86, y))
s.power('+5V', (x - 22.86, y))
stub('J3', 2, 'MMU_RX', 7.62, True)
stub('J3', 3, 'MMU_TX', 7.62, True)
x, y = s.pin('J3', 4)
s.wire((x, y), (x - 22.86, y))
s.power('GND', (x - 22.86, y))
stub('J3', 5, 'MMU_RESET', 7.62, True)
s.text('Dupont 1x5, the same order as on the MMU board (P1) and as the outer row of P3 on the Einsy:\n+5V, RX of the MMU, TX of the MMU, GND, RESET', (193, 81.28), 1.1)
s.place('Connector:Screw_Terminal_01x02', 'J4', 'MMU 24 V, MK3 cable', 233.68, 95.25, footprint='TerminalBlock_MetzConnect:TerminalBlock_MetzConnect_Type073_RT02602HBLU_1x02_P5.08mm_Horizontal',
        **part('C474952'), ref_at=(2.54, 0), value_at=(2.54, 2.54))
x, y = s.pin('J4', 1)
s.wire((x, y), (x - 7.62, y))
s.power('+24V', (x - 7.62, y))
ground('J4', 2, -7.62, 2.54)
s.text('Screw terminal for the two power wires of the MMU: red to pin 1, black to pin 2', (193, 109.22), 1.1)

# --- Power -------------------------------------------------------------------------------------------------------
s.box(12.7, 118.11, 284.48, 163.83)
s.text('4  POWER: 24 V 2 A adapter, 5.5/2.1 mm jack, plus in the middle', (14, 119.5), 1.8, True)
RAIL, BOTTOM = 134.62, 156.21
s.place('Connector:Barrel_Jack_Switch', 'J2', '24 V DC', 25.4, 137.16, footprint='Connector_BarrelJack:BarrelJack_Horizontal',
        **part('C381116'), ref_at=(-5.08, -7.366), value_at=(-5.08, -5.08))
s.place('Device:Polyfuse', 'F1', '2A 30V', 44.45, RAIL, 90, footprint='Fuse:Fuse_1812_4532Metric', **part('C960026'),
        ref_at=(0, -3.302), value_at=(0, 3.302), justify='center')
s.wire(s.pin('J2', 1), s.pin('F1', 1))
s.wire(s.pin('J2', 3), (35.56, s.pin('J2', 3)[1]), (35.56, BOTTOM))
s.wire(s.pin('J2', 2), (35.56, s.pin('J2', 2)[1]))
s.junction((35.56, s.pin('J2', 2)[1]))
s.power('GND', (35.56, BOTTOM))
s.place('Device:D_Schottky', 'D1', 'SS54', 60.96, RAIL, 180, footprint=SMA, **part('C22452'), ref_at=(0, -3.302), value_at=(0, 3.302), justify='center')
s.wire(s.pin('F1', 2), s.pin('D1', 2))
s.wire(s.pin('D1', 1), (134.62, RAIL))
s.place('Device:D_Zener', 'D2', 'SMBJ26A', 76.2, 144.78, 270, footprint=SMB, **part('C123820'), ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
s.wire((76.2, RAIL), s.pin('D2', 1))
s.wire(s.pin('D2', 2), (76.2, BOTTOM))
s.power('GND', (76.2, BOTTOM))
capacitor('C1', '100u 50V', 95.25, 144.78, 'C2843277', 'Capacitor_SMD:CP_Elec_8x10.5', True)
capacitor('C2', '100n 50V', 113.03, 144.78, 'C14663')
for ref, x in (('C1', 95.25), ('C2', 113.03)):
    s.wire((x, RAIL), s.pin(ref, 1))
    s.wire(s.pin(ref, 2), (x, BOTTOM))
    s.power('GND', (x, BOTTOM))
s.power('+24V', (86.36, RAIL))
s.power('PWR_FLAG', (104.14, RAIL))
s.junction((76.2, RAIL), (86.36, RAIL), (95.25, RAIL), (104.14, RAIL), (113.03, RAIL))
s.place('Regulator_Switching:XL1509-5.0', 'U3', 'XL1509-5.0E1', 144.78, 137.16, footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
        **part('C61063'), ref_at=(-7.62, -9.144), value_at=(-7.62, -6.858))
x, y = s.pin('U3', 4)
s.wire((x, y), (x - 2.54, y), (x - 2.54, BOTTOM))
s.power('GND', (x - 2.54, BOTTOM))
s.wire(s.pin('U3', 5), (144.78, BOTTOM))
s.power('GND', (144.78, BOTTOM))
s.place('Device:D_Schottky', 'D3', 'SS54', 162.56, 144.78, 270, footprint=SMA, **part('C22452'), ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
s.wire((162.56, RAIL), s.pin('D3', 1))
s.wire(s.pin('D3', 2), (162.56, BOTTOM))
s.power('GND', (162.56, BOTTOM))
s.place('Device:L', 'L1', '68u 1.8A', 177.8, RAIL, 90, footprint='Inductor_SMD:L_SOREDE_SNR.1050_10x10x5mm', **part('C5174473'),
        ref_at=(0, -2.54), value_at=(0, 2.794), justify='center')
s.wire(s.pin('U3', 2), s.pin('L1', 1))
s.wire(s.pin('L1', 2), (242.57, RAIL))
x, y = s.pin('U3', 3)
s.wire((x, y), (x + 2.54, y), (x + 2.54, 128.27), (190.5, 128.27), (190.5, RAIL))
capacitor('C3', '100u 50V', 198.12, 144.78, 'C2843277', 'Capacitor_SMD:CP_Elec_8x10.5', True)
capacitor('C4', '100u 50V', 214.63, 144.78, 'C2843277', 'Capacitor_SMD:CP_Elec_8x10.5', True)
capacitor('C5', '100n 50V', 231.14, 144.78, 'C14663')
for ref, x in (('C3', 198.12), ('C4', 214.63), ('C5', 231.14)):
    s.wire((x, RAIL), s.pin(ref, 1))
    s.wire(s.pin(ref, 2), (x, BOTTOM))
    s.power('GND', (x, BOTTOM))
s.power('+5V', (206.375, RAIL))
s.power('PWR_FLAG', (222.885, RAIL))
s.junction((162.56, RAIL), (190.5, RAIL), (198.12, RAIL), (206.375, RAIL), (214.63, RAIL), (222.885, RAIL), (231.14, RAIL))
resistor('R8', '2k2', 246.38, RAIL, 'C4190')
s.place('Device:LED', 'D5', 'green', 256.54, 144.78, 90, footprint='LED_SMD:LED_0603_1608Metric', **part('C12624'),
        ref_at=(2.54, -1.27), value_at=(2.54, 1.27), justify='right')
s.wire(s.pin('R8', 2), (256.54, RAIL), s.pin('D5', 2))
s.wire(s.pin('D5', 1), (256.54, BOTTOM))
s.power('GND', (256.54, BOTTOM))
s.text('MMU supply on', (246, 129.5), 1.1)
s.power('GND', (274.32, BOTTOM))
s.wire((274.32, BOTTOM), (274.32, 151.13))
s.power('PWR_FLAG', (274.32, 151.13))

# --- Options ------------------------------------------------------------------------------------------------------
s.box(12.7, 166.37, 170.18, 196.85)
s.text('5  OPTIONS', (14, 167.8), 1.8, True)
s.place('74xx:74LS125', 'U1', '74AHCT125', 40.64, 177.8, unit=3, ref_at=(-2.54, -7.62), value_at=(-2.54, -5.334), **AHCT)
stub('U1', 9, 'LED_3V3', 2.54, True)
ground('U1', 10)
resistor('R11', '330R', 57.15, 177.8, 'C23138')
s.wire(s.pin('U1', 8), s.pin('R11', 1))
s.place('Connector_Generic:Conn_01x03', 'J6', 'WS2812 LEDs', 78.74, 177.8, footprint='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
        MPN='pin header 1x3 2.54 mm', ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
s.wire(s.pin('R11', 2), s.pin('J6', 2))
x, y = s.pin('J6', 1)
s.wire((x, y), (x - 5.08, y), (x - 5.08, y - 1.27))
s.power('+5V', (x - 5.08, y - 1.27))
ground('J6', 3, -5.08, 1.27)
s.text('Status light, 5 V data from PB5.\n8 LEDs at most, 60 mA each at full white.', (14, 191.77), 1.1)
s.place('Connector_Generic:Conn_01x02', 'J7', '5 V in', 137.16, 177.8, dnp=True, footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
        MPN='pin header 1x2 2.54 mm', ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
x, y = s.pin('J7', 1)
s.wire((x, y), (x - 5.08, y), (x - 5.08, y - 1.27))
s.power('+5V', (x - 5.08, y - 1.27))
ground('J7', 2, -5.08, 1.27)
s.text('Only for the LITE build without U3: 5 V from J9 of the Buddy board.\nNEVER use it when U3 is fitted, two sources would fight.', (99, 191.77), 1.1)

for i in range(4):
    s.place('Mechanical:MountingHole', f'H{i + 1}', 'M3', 101.6 + 11.43 * (i % 2), 172.72 + 8.89 * (i // 2), footprint='MountingHole:MountingHole_3.2mm_M3')

NETS = {
    '+24V': 'D1.1 D2.1 C1.1 C2.1 U3.1 J5.10 J5.12 J4.1',
    '+5V': 'L1.2 U3.3 C3.1 C4.1 C5.1 R8.1 U1.14 U1.13 C6.1 R7.1 J5.5 J3.1 J6.1 J7.1',
    '+3V3_BUDDY': 'J1.7 J1.8 R1.1 R2.1 R9.1 U2.5 C7.1',
    'GND': 'J1.9 J1.10 D4.1 R10.2 J6.3 J7.2 U1.1 U1.4 U1.10 U1.12 U1.7 C6.2 U2.3 C7.2 J5.7 J5.9 J5.11 J3.4 J4.2 J2.2 J2.3 D2.2 C1.2 C2.2 '
           'U3.4 U3.5 U3.6 U3.7 U3.8 D3.2 C3.2 C4.2 C5.2 D5.1',
    'RESET_3V3': 'J1.1 R1.2 U1.5', 'TX_3V3': 'J1.3 R2.2 U1.2', 'RX_3V3': 'J1.4 R5.1', 'LED_3V3': 'J1.2 R10.1 U1.9', 'led out': 'U1.8 R11.1', 'led data': 'R11.2 J6.2',
    'MMU_RX': 'R3.2 J5.1 J3.2', 'MMU_RESET': 'R4.2 J5.6 J3.5', 'MMU_TX': 'R6.2 R7.2 J5.3 J3.3',
    'tx': 'U1.3 R3.1', 'reset': 'U1.6 R4.1', 'rx in': 'R6.1 U2.2', 'rx out': 'U2.4 R5.2',
    'jack': 'J2.1 F1.1', 'fused': 'F1.2 D1.2', 'switch': 'U3.2 D3.1 L1.1', 'led5': 'R8.2 D5.2', 'led3': 'R9.2 D4.2',
}
# The build for experiments: no jack and no power supply, 5 V comes to J7. J4 is there for the ground wire to the MMU.
LITE = 'J1 J3 J4 J7 U1 U2 R1 R2 R3 R4 R5 R6 R7 R10 C6 C7'.split()
NOT_CONNECTED = 'J1.5 J1.6 J5.2 J5.4 J5.8 U1.11 U2.1'


def check(schematic):
    """The netlist KiCad sees has to be exactly the one above"""
    net_file = schematic.replace('.kicad_sch', '.net')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', net_file, schematic], check=True, stdout=subprocess.DEVNULL)
    nets = {}
    for n in children(children(parse(open(net_file, encoding='utf-8').read()), 'nets')[0], 'net'):
        nets[str(children(n, 'name')[0][1])] = {f'{children(p, "ref")[0][1]}.{children(p, "pin")[0][1]}' for p in children(n, 'node')}
    os.remove(net_file)
    errors = []
    for name, pins in NETS.items():
        pins = set(pins.split())
        if pins not in nets.values():
            near = max(nets.items(), key=lambda n: len(n[1] & pins))
            errors.append(f'{name}: missing {sorted(pins - near[1])}, extra {sorted(near[1] - pins)}')
    known = set(' '.join(NETS.values()).split()) | set(NOT_CONNECTED.split())
    errors += [f'unexpected net {n}: {sorted(p)}' for n, p in nets.items() if not p <= known]
    errors += [f'{p} should not be connected' for p in NOT_CONNECTED.split() if any(p in v and len(v) > 1 for v in nets.values())]
    if errors:
        sys.exit('\n'.join(errors))
    print(f'netlist OK: {len(NETS)} nets, {len(known)} pins')


def bom(path):
    """Everything for the FULL build, the column LITE tells what to leave there for the LITE one"""
    groups = {}
    for ref, (value, footprint, fields, dnp) in s.parts.items():
        if not ref.startswith(('#', 'H', 'TP')) and not dnp:
            groups.setdefault((value, footprint.split(':')[1], fields.get('LCSC', ''), fields.get('MPN', '')), []).append(ref)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN', 'LITE'])
        for (value, footprint, lcsc, mpn), refs in sorted(groups.items(), key=lambda g: g[1][0]):
            refs.sort(key=lambda r: (r[0], int(r[1:])))
            w.writerow([value, ','.join(refs), footprint, lcsc, mpn, ','.join(r for r in refs if r in LITE)])


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'adapter')
    os.makedirs(out, exist_ok=True)
    sch = os.path.join(out, NAME + '.kicad_sch')
    s.save(sch)
    check(sch)
    bom(os.path.join(out, 'bom_jlc.csv'))
    subprocess.run(['kicad-cli', 'sch', 'export', 'pdf', '-o', os.path.join(out, NAME + '.pdf'), sch], check=True, stdout=subprocess.DEVNULL)
