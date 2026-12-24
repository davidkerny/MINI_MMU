#!/usr/bin/env python3
"""Writes the schematic of Převaděč spojitosti, the adapter MINI <-> MMU3 (KiCad 7), and checks its netlist.

usage: make_schematic.py [output directory]     (needs KiCad 7 with its symbol libraries)
"""
import csv
import os
import subprocess
import sys
import textwrap

from kisch import Sheet, children, parse

NAME = 'prevadec_spojitosti'
R0805 = 'Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder'
LED0805 = 'LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder'
SMA, SOT23, HEADER = 'Diode_SMD:D_SMA', 'Package_TO_SOT_SMD:SOT-23', 'Connector_PinHeader_2.54mm:PinHeader_1x{:02}_P2.54mm_Vertical'
SCREWS = 'MINI_MMU:Terminal_2xM4_P14.0mm'
C0805 = 'Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder'
RADIAL = 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm'
TESTPOINT = 'MINI_MMU:TestPoint_D1.2mm_Drill0.6mm'

DATE = '2026-12-24'
s = Sheet(NAME, 'Převaděč spojitosti: Buddy J23 to MMU3', 'F', DATE,
          ('Level shifter, 24 V input and 5.6 V for an MMU on the Original Prusa MINI',
           'Untested on real hardware. Read hardware/README.md before powering anything up.',
           'https://github.com/davidkerny/MINI_MMU'))

# JLCPCB / LCSC number -> what it is. Value, package and stock checked on 2026-12-24
PARTS = {
    'C17414': 'UNI-ROYAL 0805W8F1002T5E',
    'C17513': 'UNI-ROYAL 0805W8F1001T5E',
    'C17633': 'UNI-ROYAL 0805W8F3302T5E',
    'C17673': 'UNI-ROYAL 0805W8F4701T5E',
    'C18359': 'UNI-ROYAL 0805W8F3601T5E',
    'C2297': 'KENTO KT-0805G',
    'C84256': 'NATIONSTAR NCD0805R1',
    'C7420339': 'R+O BSS138',
    'C7420349': 'R+O HL3401A',
    'C19077516': 'R+O SMF26CA',
    'C74192': 'XLSEMI XL1509-ADJE1',
    'C7420367': 'R+O SS36',
    'C28323': 'Samsung CL21B105KBFNNNE',
    'C400315': 'Shun Xiang Nuo PK0810-101MB',
    'C6718396': 'KNSCHA 152EC0416',
    'C369101': 'Jinrui JK30-135',
    'C8885': 'BOOMELE XH-10A',
    'C3010533': 'HCTL HC-DC-005-2.0T',
    'C492404': 'XFCN PZ254V-11-05P',
    'C563952': 'Molex 503154-1290',
    # options
    'C7420348': 'R+O HL3400A',
    'C64898': 'MDD SM4007PL',
    'C492409': 'XFCN PZ254V-11-10P',
    'C2691448': 'XFCN PZ254V-11-04P',
}


def part(lcsc):
    return {'LCSC': lcsc, 'MPN': PARTS[lcsc]}


def resistor(ref, value, x, y, horizontal=False, dnp=False):
    lcsc = {'10k': 'C17414', '1k': 'C17513', '33k': 'C17633', '3k6': 'C18359', '4k7': 'C17673'}[value]
    s.place('Device:R', ref, value, x, y, 90 if horizontal else 0, footprint=R0805, dnp=dnp, **part(lcsc),
            ref_at=(0, -2.286) if horizontal else (1.778, -1.016), value_at=(0, 2.286) if horizontal else (1.778, 1.016),
            justify='center' if horizontal else 'left')


def header(ref, pins, value, x, y, lcsc, **options):
    s.place(f'Connector_Generic:Conn_01x{pins:02}', ref, value, x, y, footprint=HEADER.format(pins), **part(lcsc),
            **{'ref_at': (2.54, -1.27), 'value_at': (2.54, 1.27), **options})


def led(ref, value, x, y, lcsc='C2297', angle=90):
    """Anode up, at 270 degrees down"""
    s.place('Device:LED', ref, value, x, y, angle, footprint=LED0805, **part(lcsc), ref_at=(2.54, -1.27), value_at=(2.54, 1.27), justify='right' if angle == 90 else 'left')


def light(r, value, d, name, x, top):
    """Resistor and green LED under it, to the ground"""
    resistor(r, value, x, top + 3.81)
    led(d, name, x, top + 11.43)
    s.power('GND', s.pin(d, 1))


def testpoint(ref, value, x, y, angle=0):
    s.place('Connector:TestPoint', ref, value, x, y, angle, footprint=TESTPOINT, ref_at=(4.572, 0) if angle else (1.524, -2.54), hide=('value',))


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


def shifter(number, x, y, printer_net, r_printer, r_mmu=None, pull_up='4k7', left=17.78, right=15.24, dnp=False):
    """One transistor of the level shifter: gate at 3.3 V of the printer, source to the printer, drain to the MMU. Returns the drain"""
    s.place('Transistor_FET:BSS138', number, 'BSS138', x, y - 2.54, 270, footprint=SOT23, dnp=dnp, **part('C7420339'),
            ref_at=(0, 5.334), value_at=(0, 7.62), justify='center')
    source, drain, gate = s.pin(number, 2), s.pin(number, 3), s.pin(number, 1)
    left, right, top = x - left, x + right, y - 10.16
    resistor(r_printer, '10k', left, y - 6.35, dnp=dnp)
    s.wire((left - 5.08, y), source)
    s.label(printer_net, (left - 5.08, y), 180)
    s.wire((left, y - 2.54), (left, y))
    s.junction((left, y))
    s.wire((left, top), (gate[0], top), gate)
    s.label('+3V3', (left, top), 180)
    if r_mmu:
        resistor(r_mmu, pull_up, right, y - 6.35, dnp=dnp)
        s.power('+5V6', (right, top))
        s.wire((right, y - 2.54), (right, y))
        s.junction((right, y))
    return drain


# --- Printer -----------------------------------------------------------------------------------------------------
s.box(12.7, 15.24, 88.9, 113.03)
s.text('1  PRINTER: Buddy board', (14, 16.6), 1.8, True)
s.place('Connector_Generic:Conn_01x10', 'J23', 'BUDDY J23, cable 1:1', 40.64, 40.64, footprint='MINI_MMU:XH-10A_1x10_P2.50mm_Vertical',
        ref_at=(-1.27, -16.51), value_at=(-1.27, -14.224), **part('C8885'))
header('J7', 10, 'the same, 2.54 mm', 40.64, 86.36, 'C492409', dnp=True, ref_at=(-1.27, -16.51), value_at=(-1.27, -14.224))
for ref in ('J23', 'J7'):
    for pin, net in ((1, 'PE0'), (2, 'PB5'), (3, 'PB6_TX'), (4, 'PB7_RX'), (7, '+3V3')):
        stub(ref, pin, net, 7.62, True)
    s.no_connect(s.pin(ref, 5), s.pin(ref, 6))
    x, y = s.pin(ref, 8)
    s.wire((x, y), (x - 2.54, y), (x - 2.54, y - 2.54))
    s.junction((x - 2.54, y - 2.54))
    x, y = s.pin(ref, 10)
    s.wire(s.pin(ref, 9), (x - 2.54, y - 2.54), (x - 2.54, y))
    s.wire((x, y), (x - 2.54, y), (x - 2.54, y + 1.27))
    s.junction((x - 2.54, y))
    s.power('GND', (x - 2.54, y + 1.27))
s.text('J23 here is a JST XH, 2.5 mm. J23 of the Buddy board is a Molex\nMicroClasp, 2.0 mm, its plug is 51382-1000.', (14, 63.5), 1.1)
s.text('Pins 5 and 6 are the I2C bus of the printer EEPROM. NEVER connect them.\n'
       'Pins 7 and 8 are one 3.3 V output, 50 mA at most. The adapter takes 2 mA.\n'
       'R83 on the Buddy board (between pins 3 and 4) must not be fitted.', (14, 106.68), 1.1)
light('R7', '1k', 'D3', '3V3', 66.04, 78.74)
s.label('+3V3', (66.04, 78.74), 0)
for i in range(4):
    s.place('Mechanical:MountingHole', f'H{i + 1}', 'M3', 66.04 + 5.08 * i, 40.64, footprint='MountingHole:MountingHole_3.2mm_M3', hide=('value',),
            ref_at=(0, 2.54), justify='center')

# --- Level shifter -----------------------------------------------------------------------------------------------
s.box(91.44, 15.24, 187.96, 113.03)
s.text('2  LEVEL SHIFTER: either side may be without power', (92.74, 16.6), 1.8, True)
for number, y, net, refs, mmu in (('Q1', 38.1, 'PE0', ('R1', 'R4'), 'MMU_RESET'), ('Q2', 63.5, 'PB6_TX', ('R2', 'R5'), 'MMU_RX'), ('Q3', 88.9, 'PB7_RX', ('R3',), 'MMU_TX')):
    drain = shifter(number, 134.62, y, net, *refs)
    if number == 'Q2':
        resistor('R6', '1k', 160.02, y, True)
        s.wire(drain, s.pin('R6', 1))
        s.wire(s.pin('R6', 2), (168.91, y))
    else:
        s.wire(drain, (168.91, y))
    s.label(mmu, (168.91, y), 0)
s.text('Printer off: the transistors are closed, no 5 V gets to its processor.\n'
       'MMU off: R6 keeps the current into the dead chip at 2 mA.\n'
       'RESET needs the whole step from 5 V to 0 V, the input of the MMU goes through a capacitor.\n'
       'R4 and R5 take 2 mA from the converter.', (92.74, 102.87), 1.1)

# --- MMU ---------------------------------------------------------------------------------------------------------
s.box(190.5, 15.24, 284.48, 113.03)
s.text('3  MMU3: use the MK4 cable OR the MK3 cable', (191.8, 16.6), 1.8, True)
s.place('Connector_Generic_MountingPin:Conn_02x06_Odd_Even_MountingPin', 'J5', 'MMU, MK4 cable', 233.68, 36.83, footprint='MINI_MMU:Molex_CLIK-Mate_503154-1290',
        ref_at=(-1.27, -10.16), value_at=(-1.27, -7.874), **part('C563952'))
stub('J5', 1, 'MMU_RX', 7.62, True)
stub('J5', 3, 'MMU_TX', 7.62, True)
for i, pin in enumerate((2, 4, 8)):
    x, y = s.pin('J5', pin)
    s.wire((x, y), (x + 2.54, y))
    testpoint(f'TP{i + 1}', f'J5 pin {pin}', x + 2.54, y, 270)
stub('J5', 6, 'MMU_RESET', 15.24)
x, y = s.pin('J5', 5)
s.wire((x, y), (x - 22.86, y))
s.power('+5V6', (x - 22.86, y))
x7, y7 = s.pin('J5', 7)
x11, y11 = s.pin('J5', 11)
s.wire((x7, y7), (x7 - 2.54, y7), (x7 - 2.54, y11), (x7 - 2.54, y11 + 1.27))
s.wire(s.pin('J5', 9), (x7 - 2.54, s.pin('J5', 9)[1]))
s.wire((x11, y11), (x7 - 2.54, y11))
s.junction((x7 - 2.54, s.pin('J5', 9)[1]), (x7 - 2.54, y11))
s.power('GND', (x7 - 2.54, y11 + 1.27))
s.power('GND', s.pin('J5', 'MP'))
x, y = s.pin('J5', 10)
x12, y12 = s.pin('J5', 12)
s.wire((x, y), (x + 33.02, y), (x + 33.02, y - 3.81))
s.wire((x12, y12), (x12 + 33.02, y12), (x12 + 33.02, y))
s.junction((x + 33.02, y))
s.power('+24V', (x + 33.02, y - 3.81))
s.text('Molex CLIK-Mate 503154-1290, the same connector and pinout as J6 (MMU) of the xBuddy.\n'
       'Pins 2, 4 (RS485) and 8 (AC fault) are not used by the MMU3, they end in test points.', (191.8, 57.15), 1.1)
header('J3', 5, 'MMU signals, MK3 cable', 233.68, 73.66, 'C492404')
x, y = s.pin('J3', 1)
s.wire((x, y), (x - 22.86, y))
s.power('+5V6', (x - 22.86, y))
stub('J3', 2, 'MMU_RX', 7.62, True)
stub('J3', 3, 'MMU_TX', 7.62, True)
x, y = s.pin('J3', 4)
s.wire((x, y), (x - 22.86, y))
s.power('GND', (x - 22.86, y))
stub('J3', 5, 'MMU_RESET', 7.62, True)
s.text('Dupont 1x5, the same order as on the MMU board (P1) and as the outer row of P3 on the Einsy:\n'
       '+5V, RX of the MMU, TX of the MMU, GND, RESET. The brown wire of the cable is RESET.', (191.8, 83.82), 1.1)
s.place('Connector:Screw_Terminal_01x02', 'J4', 'MMU 24 V, MK3 cable', 233.68, 96.52, footprint=SCREWS, ref_at=(2.54, 0), value_at=(2.54, 2.54))
x, y = s.pin('J4', 1)
s.wire((x, y), (x - 7.62, y))
s.power('+24V', (x - 7.62, y))
ground('J4', 2, -7.62, 2.54)
s.text('Two holes for M4 screws, the power wires of the MK3 cable have M4 forks', (191.8, 109.22), 1.1)

# --- Power -------------------------------------------------------------------------------------------------------
s.box(12.7, 115.57, 149.86, 163.83)
s.text('4  24 V INPUT: jack (plus in the middle) OR two wires from the printer, never both', (14, 116.9), 1.8, True)
RAIL, BOTTOM = 133.35, 157.48


def column(ref, first, last, x):
    """A part standing between the rail and the ground"""
    s.wire((x, RAIL), s.pin(ref, first))
    s.wire(s.pin(ref, last), (x, BOTTOM))
    s.power('GND', (x, BOTTOM))


s.place('Connector:Barrel_Jack_Switch', 'J2', '24 V 2 A adapter', 25.4, RAIL + 2.54, footprint='MINI_MMU:BarrelJack_DC-005',
        **part('C3010533'), ref_at=(-5.08, -9.652), value_at=(-5.08, -7.366))
s.wire(s.pin('J2', 3), (35.56, s.pin('J2', 3)[1]), (35.56, 140.97))
s.wire(s.pin('J2', 2), (35.56, s.pin('J2', 2)[1]))
s.junction((35.56, s.pin('J2', 2)[1]))
s.power('GND', (35.56, 140.97))
s.place('Connector:Screw_Terminal_01x02', 'J6', 'printer wires', 20.32, 151.13, 180, footprint=SCREWS, ref_at=(-5.08, -6.858), value_at=(-5.08, -4.572), justify='right')
stub('J6', 2, '24V_IN', 2.54)
ground('J6', 1, 2.54, 1.27)
s.text('Two holes for M4 screws. 2 A fuse at the printer\nend! Wires swapped: only it helps', (14, 159.8), 1.1)
s.place('Device:Polyfuse', 'F1', '1.35A 30V', 60.96, RAIL, 90, footprint='MINI_MMU:PTC_Radial_9.2x3.0mm_P5.10mm', **part('C369101'),
        ref_at=(0, -3.302), value_at=(0, 3.302), justify='center')
s.wire(s.pin('J2', 1), s.pin('F1', 1))
s.label('24V_IN', (33.528, RAIL), 0)
resistor('R11', '10k', 45.72, RAIL + 3.81)
led('D5', '24V IN', 45.72, RAIL + 11.43)
led('D6', 'WRONG', 58.42, RAIL + 11.43, 'C84256', 270)
s.wire(s.pin('D5', 2), s.pin('D6', 1))
s.wire(s.pin('D5', 1), s.pin('D6', 2))
s.junction((45.72, RAIL), s.pin('D5', 2), s.pin('D5', 1))
s.power('GND', s.pin('D5', 1))
s.place('Device:D_TVS', 'D1', 'SMF26CA', 74.93, 143.51, 270, footprint='Diode_SMD:D_SOD-123F', **part('C19077516'), ref_at=(1.905, -1.27), value_at=(1.905, 1.27))
column('D1', 1, 2, 74.93)
for ref, y in (('Q4', RAIL + 2.54), ('Q5', RAIL + 17.78)):
    s.place('Transistor_FET:AO3401A', ref, 'HL3401A', 96.52, y, 90, footprint=SOT23, **part('C7420349'), ref_at=(0, -7.62), value_at=(0, -5.334), justify='center')
gate, low = s.pin('Q4', 1), s.pin('Q5', 1)
s.wire(s.pin('F1', 2), s.pin('Q4', 3))
s.wire(s.pin('Q5', 3), (87.63, s.pin('Q5', 3)[1]), (87.63, RAIL))
s.wire(s.pin('Q5', 2), (105.41, s.pin('Q5', 2)[1]), (105.41, RAIL))
resistor('R8', '10k', 114.3, RAIL + 3.81)
resistor('R9', '33k', 114.3, gate[1] + 6.35)
s.wire(gate, (114.3, gate[1]), s.pin('R9', 1))
s.wire(low, (109.22, low[1]), (109.22, gate[1]))
s.wire(s.pin('R9', 2), (114.3, BOTTOM))
s.power('GND', (114.3, BOTTOM))
s.junction((74.93, RAIL), (87.63, RAIL), (105.41, RAIL), (109.22, gate[1]), (114.3, gate[1]))
s.text('Plus and minus\nswapped: both\nstay closed', (78.74, 154.94), 1.1)
s.wire(s.pin('Q4', 2), (137.16, RAIL))
s.power('+24V', (120.65, RAIL))
s.power('PWR_FLAG', (128.27, RAIL))
s.junction(*[(x, RAIL) for x in (114.3, 120.65, 128.27)])
light('R12', '10k', 'D7', '24V OUT', 137.16, RAIL)
s.power('GND', (127, BOTTOM))
s.wire((127, BOTTOM), (127, 154.94))
s.power('PWR_FLAG', (127, 154.94))

# --- 5.6 V: +5V6 -------------------------------------------------------------------------------------------------
s.box(152.4, 115.57, 284.48, 163.83)
s.text('5  5.6 V, 0.7 A: for the level shifter and for an old MMU without its power board', (153.7, 116.9), 1.8, True)
s.text('5.6 V and not 5 V: the fuse and the diode on the 5 V input of the MMU board take 0.6 V.', (153.7, 121.5), 1.1)
s.power('+24V', (157.48, RAIL))
electrolytic = dict(footprint=RADIAL, ref_at=(2.794, -1.27), value_at=(2.794, 1.27), **part('C6718396'))
s.place('Device:C_Polarized', 'C1', '100u 35V', 162.56, 142.24, **electrolytic)
column('C1', 1, 2, 162.56)
s.place('Device:C', 'C3', '1u 50V', 177.8, 142.24, footprint=C0805, **part('C28323'), ref_at=(2.794, -1.27), value_at=(2.794, 1.27))
column('C3', 1, 2, 177.8)
s.place('Regulator_Switching:XL1509-ADJ', 'U1', 'XL1509-ADJE1', 198.12, RAIL + 2.54, footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', **part('C74192'),
        ref_at=(-7.112, -7.366), value_at=(-3.81, -7.366))
s.wire((157.48, RAIL), s.pin('U1', 1))
s.junction((162.56, RAIL), (177.8, RAIL))
for pin in (4, 5):
    x, y = s.pin('U1', pin)
    s.wire((x, y), (x, BOTTOM))
    s.power('GND', (x, BOTTOM))
x, y = s.pin('U1', 3)
s.wire((x, y), (x, 147.32))
s.label('FB', (x, 147.32), 270)
s.place('Device:D_Schottky', 'D2', 'SS36', 214.63, 142.24, 270, footprint=SMA, **part('C7420367'), ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
column('D2', 1, 2, 214.63)
s.place('Device:L', 'L1', '100u 0.9A', 224.79, RAIL, 90, footprint='Inductor_THT:L_Radial_D10.0mm_P5.00mm_Fastron_07M', **part('C400315'),
        ref_at=(0, -4.572), value_at=(0, -2.286), justify='center')
s.wire(s.pin('U1', 2), s.pin('L1', 1))
s.place('Device:C_Polarized', 'C2', '100u 35V', 233.68, 142.24, **electrolytic)
column('C2', 1, 2, 233.68)
resistor('R13', '3k6', 250.19, RAIL + 6.35)  # should 5V6 ever ring on a scope: 3.3 nF on top of R13, the datasheet asks for it above 10 V only
resistor('R14', '1k', 250.19, RAIL + 17.78)
s.wire((250.19, RAIL), s.pin('R13', 1))
s.wire(s.pin('R13', 2), s.pin('R14', 1))
s.wire(s.pin('R14', 2), (250.19, BOTTOM))
s.power('GND', (250.19, BOTTOM))
s.wire((250.19, 144.78), (254, 144.78))
s.junction((250.19, 144.78))
s.label('FB', (254, 144.78), 0)
s.text('1.23 V x (1 + R13 / R14)\n= 5.66 V', (254, 157.5), 1.1)
s.wire(s.pin('L1', 2), (274.32, RAIL))
s.power('+5V6', (259.08, RAIL))
s.power('PWR_FLAG', (266.7, RAIL))
light('R10', '1k', 'D4', '5V6', 274.32, RAIL)
s.junction(*[(x, RAIL) for x in (214.63, 233.68, 250.19, 259.08, 266.7)])

# --- Option ------------------------------------------------------------------------------------------------------
s.box(12.7, 166.37, 139.7, 198.12)
s.text('6  OPTION, NOT FITTED: one output on PB5', (14, 167.8), 1.8, True)
s.text('Fit D8: a switch for 24 V, 0.5 A: a fan, light or relay between OUT and +24V.\n'
       'Or fit D9 and R17: 5 V and data for a WS2812 light. NEVER D8 and R17 together,\n'
       '24 V would get to the light. The firmware does not drive this output yet.', (60, 189.5), 1.1)
OUT, GATE = 179.07, 184.15
resistor('R15', '1k', 31.75, GATE, True, dnp=True)
stub('R15', 1, 'PB5', 5.08, True)
resistor('R16', '10k', 41.91, 187.96, dnp=True)
s.place('Transistor_FET:AO3400A', 'Q6', 'HL3400A', 52.07, GATE, footprint=SOT23, dnp=True, **part('C7420348'), ref_at=(5.08, 0), value_at=(5.08, 2.286))
s.wire(s.pin('R15', 2), s.pin('Q6', 1))
s.junction((41.91, GATE))
s.power('GND', s.pin('R16', 2))
s.power('GND', s.pin('Q6', 2))
s.place('Device:D_Schottky', 'D8', 'SS36', 83.82, 175.26, 270, footprint=SMA, dnp=True, **part('C7420367'), ref_at=(2.54, -1.27), value_at=(2.54, 1.27))
resistor('R17', '1k', 109.22, 175.26, dnp=True)
s.place('Device:D', 'D9', 'SM4007', 99.06, 171.45, 180, footprint='Diode_SMD:D_SOD-123F', dnp=True, **part('C64898'),
        ref_at=(0, 2.286), value_at=(0, 4.318), justify='center')
header('J8', 4, 'output', 129.54, 176.53, 'C2691448', dnp=True, ref_at=(2.54, 1.27), value_at=(2.54, 3.81))
s.wire(s.pin('Q6', 3), s.pin('J8', 3))
s.label('OUT', (91.44, OUT), 0)
s.junction(s.pin('D8', 2), s.pin('R17', 2))
s.power('+24V', s.pin('D8', 1))
s.power('+5V6', s.pin('D9', 2))
x, y = s.pin('J8', 1)
s.wire(s.pin('D9', 1), s.pin('R17', 1), (115.57, s.pin('R17', 1)[1]), (115.57, y), (x, y))
s.junction(s.pin('R17', 1))
for pin, net, angle in ((2, 'GND', 270), (4, '+24V', 90)):
    s.power(net, s.pin('J8', pin), angle)

NETS = {
    '24V_IN': 'J2.1 J6.2 F1.1 R11.1', 'fused': 'F1.2 D1.1 Q4.3 Q5.3', 'gate': 'Q4.1 Q5.1 R8.2 R9.1',
    '+24V': 'Q4.2 Q5.2 R8.1 R12.1 J5.10 J5.12 J4.1 C1.1 C3.1 U1.1 D8.1 J8.4', 'switching': 'U1.2 D2.1 L1.1',
    '+5V6': 'L1.2 C2.1 R13.1 R10.1 R4.1 R5.1 J5.5 J3.1 D9.2', 'FB': 'U1.3 R13.2 R14.1', '5 V for the light': 'D9.1 R17.1 J8.1',
    '+3V3': 'J23.7 J23.8 J7.7 J7.8 R1.1 R2.1 R3.1 Q1.1 Q2.1 Q3.1 R7.1',
    'GND': 'J23.9 J23.10 J7.9 J7.10 J2.2 J2.3 J6.1 J3.4 J4.2 J5.7 J5.9 J5.11 J5.MP J8.2 D1.2 R9.2 R16.2 Q6.2 '
           'C1.2 C2.2 C3.2 D2.2 R14.2 U1.4 U1.5 U1.6 U1.7 U1.8 D3.1 D4.1 D5.1 D6.2 D7.1',
    'light 3V3': 'R7.2 D3.2', 'light 5V6': 'R10.2 D4.2', 'light 24V IN': 'R11.2 D5.2 D6.1', 'light 24V OUT': 'R12.2 D7.2',
    'PE0': 'J23.1 J7.1 R1.2 Q1.2', 'PB5': 'J23.2 J7.2 R15.1', 'PB6_TX': 'J23.3 J7.3 R2.2 Q2.2', 'PB7_RX': 'J23.4 J7.4 R3.2 Q3.2',
    'MMU_RESET': 'Q1.3 R4.2 J5.6 J3.5', 'tx': 'Q2.3 R5.2 R6.1', 'MMU_RX': 'R6.2 J5.1 J3.2', 'MMU_TX': 'Q3.3 J5.3 J3.3',
    'spare 2': 'J5.2 TP1.1', 'spare 4': 'J5.4 TP2.1', 'spare 8': 'J5.8 TP3.1',
    'gate of the output': 'R15.2 R16.1 Q6.1', 'OUT': 'Q6.3 D8.2 R17.2 J8.3',
}
NOT_CONNECTED = 'J23.5 J23.6 J7.5 J7.6'


def check(schematic, net_file):
    """The netlist KiCad sees has to be exactly the one above"""
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', net_file, schematic], check=True, stdout=subprocess.DEVNULL)
    nets = {}
    for n in children(children(parse(open(net_file, encoding='utf-8').read()), 'nets')[0], 'net'):
        nets[str(children(n, 'name')[0][1])] = {f'{children(p, "ref")[0][1]}.{children(p, "pin")[0][1]}' for p in children(n, 'node')}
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


FITTED = {ref for ref, (_, _, fields, dnp) in s.parts.items() if 'LCSC' in fields and not dnp}
ORDERS = {'all': FITTED, 'smd': {ref for ref in FITTED if ref[0] in 'RQDU' or ref == 'C3'}}  # what JLCPCB mounts


def names(refs):
    """R1 R2 R3 D4 -> D4, R1 to R3"""
    kinds = {}
    for ref in refs:
        kinds.setdefault(ref.rstrip('0123456789'), set()).add(int(ref.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ')))
    words = []
    for kind, numbers in sorted(kinds.items()):
        for first in sorted(n for n in numbers if n - 1 not in numbers):
            last = next(n for n in range(first, 1000) if n + 1 not in numbers)
            words.append(f'{kind}{first}' if last == first else f'{kind}{first} {kind}{last}' if last == first + 1 else f'{kind}{first} to {kind}{last}')
    return ', '.join(words)


OPTIONS = {ref for ref, (_, _, fields, dnp) in s.parts.items() if 'LCSC' in fields and dnp}
COPPER = {ref for ref, (_, _, fields, _) in s.parts.items() if 'LCSC' not in fields and ref[0] not in '#H'}
s.text(f'WHAT IS FITTED: {len(FITTED)} parts', (142.24, 167.8), 1.6, True)
s.text('\n'.join([*textwrap.wrap(names(FITTED), 34), '', 'NOT FITTED:', *textwrap.wrap(names(OPTIONS), 34), '', 'ONLY COPPER:', *textwrap.wrap(names(COPPER), 34)]), (142.24, 171.45), 1.1)


def bom(path, refs):
    """Parts list the way JLCPCB wants it: one line for one part number"""
    groups, values = {}, {}
    for ref in refs:
        value, footprint, fields, _ = s.parts[ref]
        key = footprint.split(':')[1], fields['LCSC'], fields['MPN']
        groups.setdefault(key, []).append(ref)
        values.setdefault(key, set()).add(value)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN'])
        for (footprint, lcsc, mpn), of in sorted(groups.items(), key=lambda g: min(g[1])):
            value = values[footprint, lcsc, mpn]
            w.writerow([value.pop() if len(value) == 1 else mpn, ','.join(sorted(of, key=lambda r: (r.rstrip('0123456789'), int(r.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))))), footprint, lcsc, mpn])


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'adapter')
    os.makedirs(os.path.join(out, 'jlc'), exist_ok=True)
    sch = os.path.join(out, NAME + '.kicad_sch')
    s.save(sch)
    check(sch, os.path.join(out, NAME + '.net'))
    for name, refs in ORDERS.items():
        bom(os.path.join(out, 'jlc', f'bom_{name}.csv'), refs)
    bom(os.path.join(out, 'jlc', 'bom_options.csv'), OPTIONS)
    subprocess.run(['kicad-cli', 'sch', 'export', 'pdf', '-o', os.path.join(out, NAME + '.pdf'), sch], check=True, stdout=subprocess.DEVNULL)
